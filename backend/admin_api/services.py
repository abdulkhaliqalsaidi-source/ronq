from typing import Any

from django.contrib.auth import authenticate
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.tokens import RefreshToken

from core.models import AdminAuditLog, StoreSettings


def get_client_ip(request) -> str | None:
    """Extract client IP address from request headers."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_admin_action(
    *,
    user,
    action: str,
    resource_type: str,
    resource_id: str,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
) -> AdminAuditLog:
    """Record an administrative action in AdminAuditLog."""
    return AdminAuditLog.objects.create(
        user=user,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        details=details or {},
        ip_address=ip_address,
    )


@transaction.atomic
def authenticate_admin_user(
    *,
    username: str,
    password: str,
    ip_address: str | None = None,
) -> dict[str, Any]:
    """Authenticate a staff/superuser and issue JWT access + refresh tokens."""
    user = authenticate(username=username, password=password)
    if user is None:
        raise AuthenticationFailed("اسم المستخدم أو كلمة المرور غير صحيحة.")
    if not user.is_active:
        raise PermissionDenied("هذا الحساب معطّل حالياً.")
    if not (user.is_staff or user.is_superuser):
        raise PermissionDenied("هذا الحساب لا يملك صلاحيات الدخول إلى لوحة التحكم.")

    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])

    refresh = RefreshToken.for_user(user)
    log_admin_action(
        user=user,
        action="admin_login",
        resource_type="user",
        resource_id=str(user.pk),
        details={"username": user.username},
        ip_address=ip_address,
    )

    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": {
            "id": user.pk,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "is_superuser": user.is_superuser,
            "roles": list(user.groups.values_list("name", flat=True)),
            "permissions": sorted(user.get_all_permissions()),
        },
    }


@transaction.atomic
def update_store_settings(
    *,
    validated_data: dict[str, Any],
    actor,
    ip_address: str | None = None,
) -> StoreSettings:
    """Update singleton StoreSettings, validate model constraints, and record audit log."""
    settings_obj = StoreSettings.get_solo()
    changed_fields: list[str] = []
    for field, value in validated_data.items():
        setattr(settings_obj, field, value)
        changed_fields.append(field)

    settings_obj.full_clean()
    settings_obj.save()

    log_admin_action(
        user=actor,
        action="update_store_settings",
        resource_type="store_settings",
        resource_id=str(settings_obj.pk),
        details={"changed_fields": changed_fields},
        ip_address=ip_address,
    )
    return settings_obj
