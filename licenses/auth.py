from datetime import timedelta
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.utils import timezone
from rest_framework import generics, permissions, serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import Profile, Role


def role_of(user):
    if user.is_superuser:
        return "Super Admin"
    profile = Profile.objects.select_related("role").filter(user=user).first()
    return profile.role.name if profile else "Employee"


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    requested_role = serializers.ChoiceField(["Employee", "Manager", "Admin"], write_only=True, default="Employee")

    class Meta:
        model = User
        fields = ["username", "email", "password", "requested_role"]

    def validate_password(self, value):
        validate_password(value)
        return value

    @transaction.atomic
    def create(self, data):
        wanted = data.pop("requested_role")
        user = User.objects.create_user(**data)
        role, _ = Role.objects.get_or_create(name="Employee")
        Profile.objects.create(user=user, role=role,
                               requested_role="" if wanted == "Employee" else wanted)
        return user


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AnonRateThrottle]


class LoginSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        user = User.objects.filter(username=attrs["username"]).first()
        profile = None
        if user:
            role, _ = Role.objects.get_or_create(name=role_of(user))
            profile, _ = Profile.objects.get_or_create(user=user, defaults={"role": role})
            if profile.locked_until and profile.locked_until > timezone.now():
                raise AuthenticationFailed("Account locked. Try again later.")
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            if profile:
                profile.failed_attempts += 1
                if profile.failed_attempts >= 5:
                    profile.locked_until = timezone.now() + timedelta(minutes=15)
                    profile.failed_attempts = 0
                profile.save()
            raise
        profile.failed_attempts = 0
        profile.locked_until = None
        profile.save()
        data["role"] = role_of(self.user)
        return data


class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer
    throttle_classes = [AnonRateThrottle]