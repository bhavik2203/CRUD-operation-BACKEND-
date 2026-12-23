from django.core.validators import MinValueValidator
from django.db import models


class License(models.Model):
    license_id = models.CharField(max_length=20, unique=True)
    software_name = models.CharField(max_length=100)
    software_company = models.CharField(max_length=100)
    license_type = models.CharField(max_length=10, choices=[
        ('Monthly', 'Monthly'), ('Annual', 'Annual'), ('Lifetime', 'Lifetime')])
    assigned_employee = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    purchase_date = models.DateField()
    expiry_date = models.DateField()
    license_cost = models.DecimalField(max_digits=10, decimal_places=2,
                                       validators=[MinValueValidator(0)])
    status = models.CharField(max_length=10, default='Active', choices=[
        ('Active', 'Active'), ('Expired', 'Expired'), ('Inactive', 'Inactive')])
    description = models.TextField()