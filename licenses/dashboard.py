from datetime import timedelta
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from .auth import role_of
from .models import ActivityLog, Department, Employee, LicenseRenewal
from .views import LicenseViewSet


def monthly(queryset, date_field, cost_field):
    rows = (queryset.annotate(month=TruncMonth(date_field)).values("month")
            .annotate(total=Sum(cost_field)).order_by("month"))
    return [{"label": r["month"].strftime("%b %Y"), "value": float(r["total"])} for r in rows]


def grouped(queryset, field):
    rows = queryset.values(field).annotate(n=Count("id")).order_by(field)
    return [{"label": r[field] or "Not set", "value": r["n"]} for r in rows]


class DashboardView(APIView):
    def get(self, request):
        role = role_of(request.user)
        view = LicenseViewSet()
        view.request = request
        qs = view.get_queryset()  # same role rules as the license list
        today = timezone.localdate()

        expired = Q(status="Expired") | (Q(expiry_date__lt=today) & ~Q(license_type="Lifetime"))
        active = ~Q(status="Inactive") & ~expired
        expiring = active & Q(expiry_date__range=(today, today + timedelta(days=30)))

        totals = qs.aggregate(
            total=Count("id"), active=Count("id", filter=active),
            expired=Count("id", filter=expired), expiring=Count("id", filter=expiring),
            purchased=Sum("purchased_seats", default=0),
            assigned=Sum("assigned_seats", default=0),
            cost=Sum("license_cost", default=0))

        cards = {
            "Total licenses": totals["total"], "Active": totals["active"],
            "Expired": totals["expired"], "Expiring in 30 days": totals["expiring"],
        }
        result = {"cards": cards, "charts": {}, "upcoming": [], "activities": []}
        result["upcoming"] = list(qs.filter(expiring).order_by("expiry_date")
                                  .values("license_id", "software_name", "expiry_date")[:10])
        if role == "Employee":  # no reports for employees
            return Response(result)

        renewals = LicenseRenewal.objects.filter(license__in=qs)
        departments = Department.objects.filter(is_deleted=False)
        employees = Employee.objects.filter(is_deleted=False)
        if role == "Manager":
            own = view.manager_department()
            departments = departments.filter(pk=own.pk)
            employees = employees.filter(department=own)

        cards.update({
            "Employees": employees.count(), "Departments": departments.count(),
            "Purchased seats": totals["purchased"], "Assigned seats": totals["assigned"],
            "Available seats": totals["purchased"] - totals["assigned"],
            "Purchase cost": float(totals["cost"]),
            "Renewal cost": float(renewals.aggregate(t=Sum("cost", default=0))["t"]),
        })
        other = totals["total"] - totals["active"] - totals["expired"]
        result["charts"] = {
            "License status": [{"label": "Active", "value": totals["active"]},
                               {"label": "Expired", "value": totals["expired"]},
                               {"label": "Inactive", "value": other}],
            "Licenses by department": grouped(qs, "department"),
            "Monthly purchase expenses": monthly(qs, "purchase_date", "license_cost"),
            "Monthly renewal expenses": monthly(renewals, "renewal_date", "cost"),
            "Assigned seats by software": [
                {"label": r["software_name"], "value": r["n"]} for r in
                qs.values("software_name").annotate(n=Sum("assigned_seats")).order_by("software_name")],
        }
        if role in ["Super Admin", "Admin"]:
            result["activities"] = list(ActivityLog.objects.order_by("-created_at")
                                        .values("description", "created_at")[:10])
        return Response(result)