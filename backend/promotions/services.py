"""
promotions.services

Business logic for coupon codes, bank BIN discounts, gift cards, and free gift rules.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Any, Tuple
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import BankBinPromotion, Coupon, GiftCard


def calculate_coupon_discount(
    *,
    coupon_code: str,
    subtotal: Decimal,
) -> Tuple[Coupon, Decimal]:
    """
    Validates a coupon against the subtotal and returns (coupon, discount_amount).
    Raises ValidationError if invalid, expired, or threshold not met.
    """
    code = (coupon_code or "").strip().upper()
    try:
        coupon = Coupon.objects.get(code__iexact=code)
    except Coupon.DoesNotExist:
        raise ValidationError("كود الكوبون المدخل غير صحيح")

    if not coupon.is_valid_now:
        raise ValidationError("كود الكوبون غير نشط أو انتهت صلاحيته")

    if subtotal < coupon.min_order_amount:
        raise ValidationError(
            f"الحد الأدنى لتفعيل هذا الكوبون هو {coupon.min_order_amount} ر.س (المجموع الحالي: {subtotal} ر.س)"
        )

    if coupon.discount_type == Coupon.DiscountType.PERCENTAGE:
        discount = (subtotal * coupon.discount_value) / Decimal("100")
        if coupon.max_discount and discount > coupon.max_discount:
            discount = coupon.max_discount
    else:  # FIXED
        discount = min(coupon.discount_value, subtotal)

    return coupon, round(discount, 2)


def calculate_bank_bin_discount(
    *,
    card_number_prefix: str,
    subtotal: Decimal,
) -> Tuple[BankBinPromotion | None, Decimal]:
    """
    Checks if first 6 digits of customer's card (BIN) qualify for an active bank campaign.
    """
    clean_bin = (card_number_prefix or "").replace(" ", "")[:6]
    if len(clean_bin) < 6:
        return None, Decimal("0.00")

    active_promos = BankBinPromotion.objects.filter(is_active=True)
    for promo in active_promos:
        if clean_bin in promo.bin_prefixes and subtotal >= promo.min_spend:
            discount = (subtotal * promo.discount_percentage) / Decimal("100")
            discount = min(discount, promo.max_discount)
            return promo, round(discount, 2)

    return None, Decimal("0.00")


def redeem_gift_card(
    *,
    card_code: str,
    required_amount: Decimal,
) -> Tuple[GiftCard, Decimal]:
    """
    Validates gift card and returns (gift_card, deducted_amount).
    """
    clean_code = (card_code or "").strip()
    try:
        card = GiftCard.objects.get(code=clean_code, is_active=True)
    except GiftCard.DoesNotExist:
        raise ValidationError("رقم بطاقة الإهداء غير صحيح أو غير نشط")

    if card.expires_at and timezone.now() > card.expires_at:
        raise ValidationError("انتهت صلاحية بطاقة الإهداء")

    if card.current_balance <= 0:
        raise ValidationError("رصيد بطاقة الإهداء صفر")

    usable_amount = min(card.current_balance, required_amount)
    return card, round(usable_amount, 2)
