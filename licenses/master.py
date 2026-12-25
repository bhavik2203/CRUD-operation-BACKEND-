from django.utils import timezone
from rest_framework import permissions, serializers, viewsets
from rest_framework.exceptions import ValidationError
from .auth import role_of
from .models import Department, Employee, Software

ADMINS = ["Super Admin", "Admin"]


class MasterPermission(permissions.IsAuthenticated):
    """Admins can change master data; Managers can only view it."""
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        role = role_of(request.user)
        if request.method in permissions.SAFE_METHODS:
            return role in ADMINS + ["Manager"]
        return role in ADMINS


class MasterSerializer(serializers.ModelSerializer):
    class Meta:
        read_only_fields = ["is_deleted", "deleted_at", "deleted_by"]


class DepartmentSerializer(MasterSerializer):
    class Meta(MasterSerializer.Meta):
        model = Department
        fields = "__all__"
        extra_kwargs = {"head": {"queryset": Employee.objects.filter(is_deleted=False)}}


class EmployeeSerializer(MasterSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta(MasterSerializer.Meta):
        model = Employee
        fields = "__all__"
        extra_kwargs = {"department": {"queryset": Department.objects.filter(is_deleted=False)}}


class SoftwareSerializer(MasterSerializer):
    class Meta(MasterSerializer.Meta):
        model = Software
        fields = "__all__"


class SoftDeleteViewSet(viewsets.ModelViewSet):
    permission_classes = [MasterPermission]

    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False).order_by("id")

    def in_use(self, obj):
        return False

    def perform_destroy(self, obj):
        if self.in_use(obj):
            raise ValidationError("This record is in use and cannot be deleted.")
        obj.is_deleted = True
        obj.deleted_at = timezone.now()
        obj.deleted_by = self.request.user
        obj.save()


class DepartmentViewSet(SoftDeleteViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer

    def in_use(self, obj):
        return (obj.employee_set.filter(is_deleted=False).exists()
                or obj.license_set.filter(is_deleted=False).exists())


class EmployeeViewSet(SoftDeleteViewSet):
    queryset = Employee.objects.select_related("department")
    serializer_class = EmployeeSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        if role_of(self.request.user) == "Manager":
            return qs.filter(department__employee__user=self.request.user)
        return qs

    def in_use(self, obj):
        return obj.assignments.filter(active=True).exists()


class SoftwareViewSet(SoftDeleteViewSet):
    queryset = Software.objects.all()
    serializer_class = SoftwareSerializer

    def in_use(self, obj):
        return obj.license_set.filter(is_deleted=False).exists()