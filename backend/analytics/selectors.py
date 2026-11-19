from __future__ import annotations
from decimal import Decimal
from typing import Any
from django.db.models import Sum, Count, Avg, Q, F
from django.utils import timezone
from orders.models import Order, OrderItem, OrderStatus
from catalog.models import Product
from returns.models import CreditNote


def get_executive_overview() -> dict[str, Any]:
    """
    Computes real-time executive dashboard KPIs and aggregated metrics.
    Uses database aggregates for optimal performance.
    """
    total_orders = Order.objects.count()
    completed_orders = Order.objects.filter(status=OrderStatus.DELIVERED).count()
    cancelled_orders = Order.objects.filter(
        status__in=[OrderStatus.CANCELLED, OrderStatus.REJECTED_ON_DELIVERY]
    ).count()

    cancellation_rate = 0.0
    if total_orders > 0:
        cancellation_rate = round((cancelled_orders / total_orders) * 100, 2)

    valid_orders = Order.objects.exclude(
        status__in=[OrderStatus.CANCELLED, OrderStatus.REJECTED_ON_DELIVERY]
    )
    valid_count = valid_orders.count()

    agg_totals = valid_orders.aggregate(
        gross=Sum("total"),
        subtotal=Sum("subtotal"),
        vat=Sum("vat_amount"),
        discount=Sum("discount_amount"),
    )

    gross_revenue = agg_totals["gross"] or Decimal("0.00")
    net_subtotal = agg_totals["subtotal"] or Decimal("0.00")
    vat_collected = agg_totals["vat"] or Decimal("0.00")
    total_discount = agg_totals["discount"] or Decimal("0.00")

    aov = Decimal("0.00")
    if valid_count > 0:
        aov = round(gross_revenue / Decimal(str(valid_count)), 2)

    # Top selling products
    top_products_qs = (
        OrderItem.objects.filter(order__in=valid_orders)
        .values("product_id", "product_name")
        .annotate(
            total_quantity=Sum("quantity"),
            total_revenue=Sum(F("unit_price") * F("quantity")),
        )
        .order_by("-total_quantity")[:5]
    )

    # Sales by fulfillment type
    delivery_stats = valid_orders.filter(fulfillment_type=Order.FulfillmentType.DELIVERY).aggregate(
        count=Count("id"), revenue=Sum("total")
    )
    pickup_stats = valid_orders.filter(fulfillment_type=Order.FulfillmentType.PICKUP).aggregate(
        count=Count("id"), revenue=Sum("total")
    )

    # Sales by city
    cities_qs = (
        valid_orders.values("city")
        .annotate(
            orders_count=Count("id"),
            revenue=Sum("total"),
        )
        .order_by("-revenue")[:5]
    )

    return {
        "kpis": {
            "gross_revenue": gross_revenue,
            "net_subtotal": net_subtotal,
            "vat_collected": vat_collected,
            "total_discounts_given": total_discount,
            "average_order_value": aov,
            "total_orders": total_orders,
            "completed_orders": completed_orders,
            "cancelled_orders": cancelled_orders,
            "cancellation_rate_percentage": cancellation_rate,
        },
        "fulfillment_breakdown": {
            "home_delivery": {
                "orders_count": delivery_stats["count"] or 0,
                "revenue": delivery_stats["revenue"] or Decimal("0.00"),
            },
            "click_and_collect": {
                "orders_count": pickup_stats["count"] or 0,
                "revenue": pickup_stats["revenue"] or Decimal("0.00"),
            },
        },
        "top_selling_products": list(top_products_qs),
        "sales_by_city": list(cities_qs),
    }


def get_zatca_vat_report(start_date=None, end_date=None) -> dict[str, Any]:
    """
    Computes standard monthly or quarterly ZATCA VAT return declaration numbers.
    Formula conforms with GAZT/ZATCA guidelines (15% standard rate).
    """
    orders_qs = Order.objects.exclude(
        status__in=[OrderStatus.CANCELLED, OrderStatus.REJECTED_ON_DELIVERY]
    )
    credit_notes_qs = CreditNote.objects.all()

    if start_date:
        orders_qs = orders_qs.filter(created_at__gte=start_date)
        credit_notes_qs = credit_notes_qs.filter(issued_at__gte=start_date)
    if end_date:
        orders_qs = orders_qs.filter(created_at__lte=end_date)
        credit_notes_qs = credit_notes_qs.filter(issued_at__lte=end_date)

    sales_agg = orders_qs.aggregate(
        gross=Sum("total"),
        vat=Sum("vat_amount"),
        count=Count("id"),
    )
    gross_sales = sales_agg["gross"] or Decimal("0.00")
    vat_output_tax = sales_agg["vat"] or Decimal("0.00")
    invoices_count = sales_agg["count"] or 0

    cn_agg = credit_notes_qs.aggregate(
        refund=Sum("amount"),
        vat=Sum("vat_amount"),
        count=Count("id"),
    )
    refunds_total = cn_agg["refund"] or Decimal("0.00")
    vat_input_deduction = cn_agg["vat"] or Decimal("0.00")
    cn_count = cn_agg["count"] or 0

    net_vat_payable = vat_output_tax - vat_input_deduction

    return {
        "period": {
            "start_date": str(start_date) if start_date else "all_time",
            "end_date": str(end_date) if end_date else "current",
        },
        "vat_standard_rate_percentage": 15.0,
        "taxable_sales": {
            "gross_amount_incl_vat": gross_sales,
            "vat_output_tax": vat_output_tax,
            "tax_invoices_issued_count": invoices_count,
        },
        "deductions_and_returns": {
            "total_refunds_incl_vat": refunds_total,
            "vat_deduction": vat_input_deduction,
            "credit_notes_issued_count": cn_count,
        },
        "net_vat_payable_to_zatca": net_vat_payable,
    }


def get_low_stock_report(threshold: int = 10) -> dict[str, Any]:
    """
    Identifies catalog inventory needing replenishment across warehouses and branches.
    """
    low_stock_qs = (
        Product.objects.filter(is_active=True, stock_quantity__gt=0, stock_quantity__lte=threshold)
        .values("id", "name", "sku", "stock_quantity", "price")
        .order_by("stock_quantity")
    )
    out_of_stock_qs = (
        Product.objects.filter(is_active=True, stock_quantity=0)
        .values("id", "name", "sku", "price")
        .order_by("name")
    )

    return {
        "threshold": threshold,
        "low_stock_count": low_stock_qs.count(),
        "out_of_stock_count": out_of_stock_qs.count(),
        "low_stock_items": list(low_stock_qs),
        "out_of_stock_items": list(out_of_stock_qs),
    }
