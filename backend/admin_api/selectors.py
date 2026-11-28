from typing import Any

from django.db.models import QuerySet
from django.utils import timezone

from affiliate.models import AffiliateStore, ClickLog, ProductOffer
from catalog.models import Brand, Category, Product, ProductImage, ProductVariant
from core.models import AdminAuditLog, NewsletterSubscriber, StoreSettings
from customers.models import Customer
from notifications.models import NotificationLog, NotificationTemplate
from reviews.models import ProductReview


def get_admin_categories() -> QuerySet[Category]:
    """Fetch categories with parent eager-loaded."""
    return Category.objects.select_related("parent").order_by("sort_order", "name")


def get_admin_brands() -> QuerySet[Brand]:
    """Fetch brands ordered for admin management."""
    return Brand.objects.all().order_by("sort_order", "name")


def get_admin_products() -> QuerySet[Product]:
    """Fetch products with category, brand, images, and variants eager-loaded."""
    return (
        Product.objects.select_related("category", "brand", "tax_class")
        .prefetch_related("images", "variants")
        .order_by("-created_at")
    )


def get_admin_product_images(*, product_id: str | None = None) -> QuerySet[ProductImage]:
    qs = ProductImage.objects.select_related("product").order_by("sort_order", "id")
    if product_id:
        qs = qs.filter(product_id=product_id)
    return qs


def get_admin_product_variants(*, product_id: str | None = None) -> QuerySet[ProductVariant]:
    qs = ProductVariant.objects.select_related("product").order_by("product_id", "title")
    if product_id:
        qs = qs.filter(product_id=product_id)
    return qs


def get_admin_customers() -> QuerySet[Customer]:
    return Customer.objects.all().order_by("-created_at")


def get_admin_reviews() -> QuerySet[ProductReview]:
    return ProductReview.objects.select_related("product").order_by("-created_at")


def get_admin_subscribers() -> QuerySet[NewsletterSubscriber]:
    return NewsletterSubscriber.objects.all().order_by("-created_at")


def get_admin_notification_templates() -> QuerySet[NotificationTemplate]:
    return NotificationTemplate.objects.all().order_by("code")


def get_admin_notification_logs() -> QuerySet[NotificationLog]:
    return NotificationLog.objects.all().order_by("-created_at")


def get_store_settings() -> StoreSettings:
    """Return the singleton StoreSettings instance."""
    return StoreSettings.get_solo()


def get_admin_profile(*, user) -> dict[str, Any]:
    """Return authenticated admin user profile, roles, and permissions."""
    return {
        "id": user.pk,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "is_superuser": user.is_superuser,
        "roles": list(user.groups.values_list("name", flat=True)),
        "permissions": sorted(user.get_all_permissions()),
    }


def get_audit_logs(
    *,
    action: str | None = None,
    resource_type: str | None = None,
) -> QuerySet[AdminAuditLog]:
    """Fetch paginated audit logs with eager-loaded actor user."""
    qs = AdminAuditLog.objects.select_related("user").order_by("-created_at")
    if action:
        qs = qs.filter(action=action)
    if resource_type:
        qs = qs.filter(resource_type=resource_type)
    return qs


def get_dashboard_overview_stats() -> dict[str, Any]:
    """Return high-level affiliate catalog KPIs for the admin dashboard home."""
    now = timezone.now()
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    products_with_offers = (
        ProductOffer.objects.filter(is_active=True, product__is_active=True)
        .values("product_id")
        .distinct()
        .count()
    )
    total_categories = Category.objects.filter(is_active=True).count()
    stores_active = AffiliateStore.objects.filter(is_active=True).count()
    offers_active = ProductOffer.objects.filter(is_active=True).count()
    total_clicks = ClickLog.objects.count()
    today_clicks = ClickLog.objects.filter(clicked_at__date=now.date()).count()

    return {
        "products": {
            "total": total_products,
            "active": active_products,
            "with_offers": products_with_offers,
        },
        "categories": {
            "total": total_categories,
        },
        "affiliate": {
            "stores_active": stores_active,
            "offers_active": offers_active,
            "total_clicks": total_clicks,
            "today_clicks": today_clicks,
        },
    }

