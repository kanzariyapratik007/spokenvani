from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'super_admin'
    if hasattr(user, 'profile'):
        return user.profile.role
    return 'student'


def role_required(*allowed_roles):
    """Backend-enforced role authorization decorator."""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect(f"/app/login/?next={request.path}")
            role = get_user_role(request.user)
            if role == 'super_admin' or role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("You do not have permission to access this workspace.")
        return _wrapped
    return decorator


def log_audit(request, action, entity_type, entity_id='', details=''):
    from apps.core.models import AuditLog
    ip = None
    if request:
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')
    AuditLog.objects.create(
        actor=request.user if request and request.user.is_authenticated else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        details=details,
        ip_address=ip,
    )
