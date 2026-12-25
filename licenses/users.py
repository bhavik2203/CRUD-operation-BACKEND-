from django.contrib.auth.models import User
from rest_framework import mixins, permissions, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from .activity import log
from .auth import role_of
from .models import Profile, Role

ROLES = ["Super Admin", "Admin", "Manager", "Employee"]


class CanManageUsers(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        return (super().has_permission(request, view)
                and role_of(request.user) in ["Super Admin", "Admin"])


def data(user):
    return {"id": user.id, "username": user.username, "email": user.email,
            "role": role_of(user), "is_active": user.is_active,
            "last_login": user.last_login}


class UserViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = User.objects.order_by("id")
    permission_classes = [CanManageUsers]

    def list(self, request):
        return Response([data(u) for u in self.get_queryset()])

    def partial_update(self, request, pk=None):
        user = self.get_object()
        actor = role_of(request.user)
        role = request.data.get("role")
        active = request.data.get("is_active")

        if user == request.user:
            raise PermissionDenied("You cannot change your own account.")
        if actor == "Admin" and role_of(user) in ["Super Admin", "Admin"]:
            raise PermissionDenied("Admins cannot modify privileged accounts.")
        if role is not None and actor != "Super Admin":
            raise PermissionDenied("Only a Super Admin can manage roles.")
        if role is not None and role not in ROLES:
            raise ValidationError({"role": "Unknown role."})
        if active is not None and not isinstance(active, bool):
            raise ValidationError({"is_active": "Use true or false."})
        if user.is_superuser and role not in (None, "Super Admin"):
            raise ValidationError({"role": "A superuser is always Super Admin."})

        if role is not None:
            row, _ = Role.objects.get_or_create(name=role)
            Profile.objects.update_or_create(user=user, defaults={"role": row})
            log(request, "role_change", "User", user.id, f"{user.username} is now {role}")
        if active is not None:
            user.is_active = active
            user.save(update_fields=["is_active"])
            log(request, "status_change", "User", user.id,
                f"{user.username} {'activated' if active else 'deactivated'}")
        return Response(data(user))