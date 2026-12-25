from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('licenses', '0002_role_license_assigned_seats_license_created_at_and_more')]
    operations = [migrations.AddField(
        model_name='profile', name='requested_role',
        field=models.CharField(blank=True, max_length=30))]

