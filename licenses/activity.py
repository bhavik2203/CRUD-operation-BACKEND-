from .models import ActivityLog


def log(request, action, module, record_id, description):
    ActivityLog.objects.create(
        user=request.user, action=action, module=module, record_id=str(record_id),
        description=description, ip_address=request.META.get("REMOTE_ADDR"))