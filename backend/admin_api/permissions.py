from rest_framework.permissions import BasePermission


class IsAdminStaff(BasePermission):
    """Allow access only to active staff or superuser accounts."""

    message = "صلاحيات الإدارة مطلوبة للوصول إلى هذا المورد."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and (user.is_staff or user.is_superuser)
        )


class HasModulePermission(BasePermission):
    """
    Checks Django model permissions declared on the view via `required_perms`.
    Superusers bypass module-level checks.
    """

    message = "لا تملك الصلاحية الكافية لتنفيذ هذا الإجراء."

    def has_permission(self, request, view) -> bool:
        user = getattr(request, "user", None)
        if not (user and user.is_authenticated and user.is_active and (user.is_staff or user.is_superuser)):
            return False
        if user.is_superuser:
            return True
        required_perms: tuple[str, ...] | list[str] = getattr(view, "required_perms", ())
        if not required_perms:
            return True
        return user.has_perms(required_perms)

