from datetime import timedelta
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView
from .auth import role_of
from .models import Department, Employee, License, Profile, Role
from .serializers import LicenseSerializer


def licenses_for(user):
    qs, role = License.objects.filter(is_deleted=False), role_of(user)
    if role in ("Super Admin", "Admin"):
        return qs
    if role == "Manager":
        return qs.filter(department_link__employee__user=user)
    return qs.filter(assignments__employee__user=user, assignments__active=True)


class LicensePermission(permissions.IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        allowed = ["Super Admin", "Admin"]
        if request.method != "DELETE":
            allowed.append("Manager")
        return role_of(request.user) in allowed


class LicenseViewSet(viewsets.ModelViewSet):
    queryset = License.objects.all()
    serializer_class = LicenseSerializer
    permission_classes = [LicensePermission]

    def get_queryset(self):
        return licenses_for(self.request.user).order_by("id")

    def save(self, serializer, **extra):
        user = self.request.user
        if role_of(user) == "Manager":
            dept = Department.objects.filter(employee__user=user).first()
            if not dept:
                raise PermissionDenied("No department is linked to your account.")
            extra.update(department_link=dept, department=dept.name)
        serializer.save(updated_by=user, **extra)

    def perform_create(self, serializer):
        self.save(serializer, created_by=self.request.user)

    def perform_update(self, serializer):
        self.save(serializer)

    def perform_destroy(self, obj):
        if obj.assignments.filter(active=True).exists():
            raise PermissionDenied("Revoke active assignments first.")
        obj.is_deleted, obj.deleted_at, obj.deleted_by = True, timezone.now(), self.request.user
        obj.save()


class Dashboard(APIView):
    def get(self, request):
        role = role_of(request.user)
        qs = licenses_for(request.user)
        today = timezone.localdate()
        live = qs.exclude(status="Inactive")
        expired = live.filter(expiry_date__lt=today).count()
        expiring = live.filter(expiry_date__range=(today, today + timedelta(days=30)))
        cards = {"Total licenses": qs.count(), "Active": live.count() - expired,
                 "Expired": expired, "Expiring in 30 days": expiring.count()}
        if role != "Employee":
            s = qs.aggregate(p=Sum("purchased_seats"), a=Sum("assigned_seats"), c=Sum("license_cost"))
            staff = Employee.objects.filter(is_deleted=False)
            if role == "Manager":
                staff = staff.filter(department__employee__user=request.user)
            cards.update({"Purchased seats": s["p"] or 0, "Assigned seats": s["a"] or 0,
                          "Available seats": (s["p"] or 0) - (s["a"] or 0),
                          "Purchase cost": s["c"] or 0, "Employees": staff.count()})
        return Response({
            "cards": cards,
            "departments": list(qs.values("department").annotate(count=Count("id")).order_by("-count")),
            "upcoming": list(expiring.order_by("expiry_date").values(
                "license_id", "software_name", "expiry_date")[:5]),
        })


class ApproveRole(APIView):
    """Super Admin only. GET lists requests, POST approves one."""
    def check(self, request):
        if role_of(request.user) != "Super Admin":
            raise PermissionDenied()

    def get(self, request):
        self.check(request)
        return Response(list(Profile.objects.exclude(requested_role="")
                             .values("user_id", "user__username", "requested_role")))

    def post(self, request, pk):
        self.check(request)
        p = get_object_or_404(Profile.objects.exclude(requested_role=""), user_id=pk)
        p.role = Role.objects.get_or_create(name=p.requested_role)[0]
        p.requested_role = ""
        p.save()
        return Response({"role": p.role.name})