from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from licenses.models import (Department, Employee, License, LicenseAssignment,
                             Profile, Role, Software)


class Command(BaseCommand):
    help = "Load demo accounts and records (development only)."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password for demo accounts")

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is for development only.")
        today = timezone.localdate()
        depts = [Department.objects.get_or_create(name=n)[0]
                 for n in ["Engineering", "HR", "Finance", "Sales", "Support"]]

        users = {}
        for username, role in [("demo_super", "Super Admin"), ("demo_admin", "Admin"),
                               ("demo_manager", "Manager"), ("demo_employee", "Employee")]:
            user, _ = User.objects.get_or_create(username=username)
            user.is_superuser = user.is_staff = role == "Super Admin"
            user.set_password(options["password"])
            user.save()
            Profile.objects.update_or_create(user=user, defaults={
                "role": Role.objects.get_or_create(name=role)[0],
                "failed_attempts": 0, "locked_until": None})
            users[username] = user

        staff = []
        for i in range(10):
            emp, _ = Employee.objects.update_or_create(employee_code=f"DEMO{i + 1:03}", defaults={
                "name": f"Demo Employee {i + 1}", "email": f"demo{i + 1}@example.com",
                "mobile": "9000000000", "department": depts[i % 5],
                "designation": "Executive", "joining_date": today - timedelta(days=200)})
            staff.append(emp)
        for emp, name in [(staff[0], "demo_manager"), (staff[5], "demo_employee")]:
            Employee.objects.filter(user=users[name]).update(user=None)
            emp.user = users[name]
            emp.save()

        names = [("AutoCAD", "Autodesk"), ("Office", "Microsoft"), ("Photoshop", "Adobe"),
                 ("IntelliJ IDEA", "JetBrains"), ("Slack", "Salesforce")]
        apps = [Software.objects.get_or_create(name=n, vendor=v, version="2026",
                defaults={"category": "Business"})[0] for n, v in names]

        for i in range(30):
            app, dept = apps[i % 5], depts[i % 5]
            lifetime = i % 10 == 9
            expiry = None if lifetime else today + timedelta(days=[-10, 5, 12, 25, 90, 200][i % 6])
            lic, _ = License.objects.update_or_create(license_id=f"DEMO-{i + 1:03}", defaults={
                "software": app, "software_name": app.name, "software_company": app.vendor,
                "license_type": "Lifetime" if lifetime else "Annual",
                "department": dept.name, "department_link": dept,
                "purchase_date": today - timedelta(days=300), "expiry_date": expiry,
                "license_cost": 1000 * (i + 1), "purchased_seats": 5, "is_deleted": False,
                "status": "Expired" if expiry and expiry < today else "Active",
                "description": "Demo record", "created_by": users["demo_admin"]})
            # demo_employee gets the first three licenses
            if i < 3:
                LicenseAssignment.objects.get_or_create(license=lic, employee=staff[5], active=True)
                lic.assigned_employee, lic.assigned_seats = staff[5].name, 1
                lic.save()

        self.stdout.write(self.style.SUCCESS("Demo data ready."))