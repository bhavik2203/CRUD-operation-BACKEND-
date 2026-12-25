from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

User = settings.AUTH_USER_MODEL


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDelete(TimeStamped):
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+")

    class Meta:
        abstract = True


class Role(TimeStamped):
    name = models.CharField(max_length=30, unique=True)


class Department(SoftDelete):
    name = models.CharField(max_length=100, unique=True)
    head = models.ForeignKey("Employee", null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="headed")
    is_active = models.BooleanField(default=True)


class Profile(TimeStamped):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.PROTECT)
    failed_attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    requested_role = models.CharField(max_length=30, blank=True)

class Employee(SoftDelete):
    user = models.OneToOneField(User, null=True, blank=True, on_delete=models.SET_NULL)
    employee_code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=15)
    department = models.ForeignKey(Department, on_delete=models.PROTECT)
    designation = models.CharField(max_length=100)
    joining_date = models.DateField()
    is_active = models.BooleanField(default=True)


class Software(SoftDelete):
    name = models.CharField(max_length=100)
    vendor = models.CharField(max_length=100)
    version = models.CharField(max_length=30)
    category = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["name", "vendor", "version"], name="unique_software")]


class License(SoftDelete):
    # existing fields
    license_id = models.CharField(max_length=20, unique=True)
    software_name = models.CharField(max_length=100)
    software_company = models.CharField(max_length=100)
    license_type = models.CharField(max_length=10, choices=[
        ('Monthly', 'Monthly'), ('Annual', 'Annual'), ('Lifetime', 'Lifetime')])
    assigned_employee = models.CharField(max_length=100, blank=True)
    department = models.CharField(max_length=100)
    purchase_date = models.DateField(db_index=True)
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    license_cost = models.DecimalField(max_digits=10, decimal_places=2,
                                       validators=[MinValueValidator(0)])
    status = models.CharField(max_length=10, default='Active', choices=[
        ('Active', 'Active'), ('Expired', 'Expired'), ('Inactive', 'Inactive')])
    description = models.TextField()

    # new fields
    software = models.ForeignKey(Software, null=True, blank=True, on_delete=models.PROTECT)
    department_link = models.ForeignKey(Department, null=True, blank=True,
                                        on_delete=models.PROTECT)
    license_key = models.CharField(max_length=255, blank=True)
    purchased_seats = models.PositiveIntegerField(default=1)
    assigned_seats = models.PositiveIntegerField(default=0)
    created_by = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+")
    updated_by = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL, related_name="+")

    class Meta:
        # Django older than 5.1: write check= instead of condition=
        constraints = [models.CheckConstraint(
            condition=Q(assigned_seats__lte=F("purchased_seats")),
            name="seats_within_limit")]

    @property
    def available_seats(self):
        return self.purchased_seats - self.assigned_seats


class LicenseAssignment(TimeStamped):
    license = models.ForeignKey(License, on_delete=models.PROTECT, related_name="assignments")
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="assignments")
    assigned_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    # True while active, None once revoked: blocks duplicate active assignments
    active = models.BooleanField(null=True, default=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["license", "employee", "active"], name="one_active_assignment")]


class LicenseRenewal(TimeStamped):
    license = models.ForeignKey(License, on_delete=models.PROTECT, related_name="renewals")
    renewal_date = models.DateField()
    previous_expiry = models.DateField()
    new_expiry = models.DateField()
    cost = models.DecimalField(max_digits=10, decimal_places=2,
                               validators=[MinValueValidator(0)])
    renewed_by = models.ForeignKey(User, null=True, on_delete=models.SET_NULL)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["license", "previous_expiry"], name="no_duplicate_renewal")]


class ActivityLog(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=30, db_index=True)
    module = models.CharField(max_length=50)
    record_id = models.CharField(max_length=30, blank=True)
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class Notification(TimeStamped):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    license = models.ForeignKey(License, null=True, blank=True, on_delete=models.CASCADE)
    message = models.CharField(max_length=255)
    is_read = models.BooleanField(default=False)
    dedupe_key = models.CharField(max_length=100, null=True, blank=True, unique=True)