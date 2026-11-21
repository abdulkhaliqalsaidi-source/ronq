from decimal import Decimal
from typing import Any

from django.db.models import Avg, Count, DecimalField, ExpressionWrapper, F, QuerySet, Sum
from django.db.models.functions import Coalesce

from b2b.models import B2BQuoteRequest
from catalog.models import Brand, Category, Product, ProductImage, ProductVariant
from core.models import AdminAuditLog, NewsletterSubscriber, StoreSettings
from customers.models import Customer
from delivery.models import Zone
from notifications.models import NotificationLog, NotificationTemplate
from orders.models import Order, OrderItem, OrderStatus
from payments.models import PaymentMethod, PaymentProof
from promotions.models import Coupon
from repairs.models import RepairTicket
from reviews.models import ProductReview
from trade_in.models import TradeInQuote


def get_admin_categories() -> QuerySet[Category]:
    """Fetch categories with parent eager-loaded."""
    return Category.objects.select_related("parent").order_by("sort_order", "name")


def get_admin_brands() -> QuerySet[Brand]:
    """Fetch brands ordered for admin management."""
    return Brand.objects.all().order_by("sort_order", "name")


def get_admin_products(*, low_stock_only: bool = False) -> QuerySet[Product]:
    """Fetch products with category, brand, images, and variants eager-loaded."""
    qs = (
        Product.objects.select_related("category", "brand", "tax_class")
        .prefetch_related("images", "variants")
        .order_by("-created_at")
    )
    if low_stock_only:
        qs = qs.filter(stock_quantity__lte=5)
    return qs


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


def get_admin_orders() -> QuerySet[Order]:
    """Fetch orders with related zone, payment method, items, and status events eager-loaded."""
    return (
        Order.objects.select_related("zone", "payment_method", "customer", "courier")
        .prefetch_related("items", "events")
        .order_by("-created_at")
    )


def get_admin_zones() -> QuerySet[Zone]:
    return Zone.objects.all().order_by("sort_order", "name")


def get_admin_payment_methods() -> QuerySet[PaymentMethod]:
    return PaymentMethod.objects.all().order_by("sort_order", "name")


def get_admin_payment_proofs() -> QuerySet[PaymentProof]:
    return PaymentProof.objects.select_related("order", "method").order_by("-created_at")


def get_admin_customers() -> QuerySet[Customer]:
    return (
        Customer.objects.annotate(
            orders_count=Count("orders"),
            total_spent=Coalesce(Sum("orders__total"), Decimal("0.00")),
        )
        .order_by("-created_at")
    )


def get_admin_coupons() -> QuerySet[Coupon]:
    return Coupon.objects.all().order_by("-created_at")


def get_admin_reviews() -> QuerySet[ProductReview]:
    return ProductReview.objects.select_related("product").order_by("-created_at")


def get_admin_subscribers() -> QuerySet[NewsletterSubscriber]:
    return NewsletterSubscriber.objects.all().order_by("-created_at")


def get_admin_b2b_quotes() -> QuerySet[B2BQuoteRequest]:
    return B2BQuoteRequest.objects.select_related("client").order_by("-created_at")


def get_admin_tradein_quotes() -> QuerySet[TradeInQuote]:
    return TradeInQuote.objects.select_related("device_model", "device_model__brand").order_by("-created_at")


def get_admin_repair_tickets() -> QuerySet[RepairTicket]:
    return RepairTicket.objects.select_related("customer").order_by("-created_at")


def get_admin_notification_templates() -> QuerySet[NotificationTemplate]:
    return NotificationTemplate.objects.all().order_by("code")


def get_admin_notification_logs() -> QuerySet[NotificationLog]:
    return NotificationLog.objects.all().order_by("-created_at")


def get_admin_analytics_summary() -> dict[str, Any]:
    """Compute revenue, average order value, status breakdown, and top products."""
    valid_orders = Order.objects.exclude(status=OrderStatus.CANCELLED)
    agg = valid_orders.aggregate(
        total_revenue=Coalesce(Sum("total"), Decimal("0.00")),
        avg_order_value=Coalesce(Avg("total"), Decimal("0.00")),
        valid_orders_count=Count("id"),
    )
    status_breakdown = list(
        Order.objects.values("status").annotate(count=Count("id")).order_by("-count")
    )
    line_total_expr = ExpressionWrapper(
        F("unit_price") * F("quantity"),
        output_field=DecimalField(max_digits=14, decimal_places=2),
    )
    top_products = list(
        OrderItem.objects.exclude(order__status=OrderStatus.CANCELLED)
        .values("product_name")
        .annotate(qty=Sum("quantity"), revenue=Coalesce(Sum(line_total_expr), Decimal("0.00")))
        .order_by("-qty")[:5]
    )
    return {
        "total_revenue": agg["total_revenue"],
        "avg_order_value": round(agg["avg_order_value"], 2),
        "valid_orders_count": agg["valid_orders_count"],
        "status_breakdown": status_breakdown,
        "top_products": top_products,
    }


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
    """Return high-level store KPIs for the admin dashboard home."""
    total_products = Product.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    low_stock_products = Product.objects.filter(is_active=True, stock_quantity__lte=5).count()
    total_categories = Category.objects.filter(is_active=True).count()
    total_orders = Order.objects.count()
    new_orders = Order.objects.filter(status=OrderStatus.NEW).count()
    total_customers = Customer.objects.count()

    return {
        "products": {
            "total": total_products,
            "active": active_products,
            "low_stock": low_stock_products,
        },
        "categories": {
            "total": total_categories,
        },
        "orders": {
            "total": total_orders,
            "new": new_orders,
        },
        "customers": {
            "total": total_customers,
        },
    }

