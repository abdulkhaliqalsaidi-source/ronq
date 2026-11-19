"""
loyalty.services

Issuance and discount calculation for Jarir Discount Cards (JDC).
"""
from __future__ import annotations
from datetime import timedelta
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from customers.models import Customer
from .models import JarirDiscountCard


@transaction.atomic
def issue_or_get_jdc(customer: Customer) -> JarirDiscountCard:
    """Issues or retrieves customer's Jarir Discount Card."""
    card, created = JarirDiscountCard.objects.get_or_create(
        customer=customer,
        defaults={
            "expires_at": timezone.now() + timedelta(days=365 * 3),  # 3-year validity
        },
    )
    return card


def calculate_jdc_book_discount(customer: Customer, items: list[dict]) -> Decimal:
    """Calculates 10% discount on book products for active JDC cardholders."""
    card = getattr(customer, "jdc_card", None)
    if not card or not card.is_active:
        return Decimal("0.00")

    from catalog.models import Product
    product_ids = [it["product_id"] for it in items]
    books = set(
        Product.objects.filter(pk__in=product_ids, item_type=Product.ItemType.BOOK)
        .values_list("pk", flat=True)
    )

    discount = Decimal("0.00")
    for it in items:
        if it["product_id"] in books:
            price = Decimal(str(it.get("price", "0")))
            qty = it.get("quantity", 1)
            line_total = price * qty
            discount += line_total * (card.discount_rate_books / Decimal("100"))

    return round(discount, 2)
