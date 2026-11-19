"""
trade_in.services

Valuation logic for smartphone and device trade-in estimator.
"""
from __future__ import annotations
from decimal import Decimal
from django.db import transaction
from .models import TradeInDeviceModel, TradeInQuote


def calculate_trade_in_value(
    *,
    device_model: TradeInDeviceModel,
    screen_condition: str,
    body_condition: str,
) -> Decimal:
    """Calculates valuation based on hardware condition deductions."""
    multiplier = Decimal("1.00")

    # Screen condition weights
    if screen_condition == TradeInQuote.ScreenCondition.MINOR_SCRATCHES:
        multiplier *= Decimal("0.85")
    elif screen_condition == TradeInQuote.ScreenCondition.CRACKED:
        multiplier *= Decimal("0.55")

    # Body condition weights
    if body_condition == TradeInQuote.BodyCondition.NORMAL_WEAR:
        multiplier *= Decimal("0.90")
    elif body_condition == TradeInQuote.BodyCondition.DAMAGED:
        multiplier *= Decimal("0.70")

    estimated = device_model.base_value * multiplier
    return round(max(Decimal("50.00"), estimated), 2)


@transaction.atomic
def create_trade_in_quote(
    *,
    customer_phone: str,
    model_id: int,
    screen_condition: str,
    body_condition: str,
) -> TradeInQuote:
    device = TradeInDeviceModel.objects.get(pk=model_id, is_active=True)
    estimated_val = calculate_trade_in_value(
        device_model=device,
        screen_condition=screen_condition,
        body_condition=body_condition,
    )

    return TradeInQuote.objects.create(
        customer_phone=customer_phone,
        device_model=device,
        screen_condition=screen_condition,
        body_condition=body_condition,
        estimated_voucher_value=estimated_val,
        status=TradeInQuote.Status.ESTIMATED,
    )
