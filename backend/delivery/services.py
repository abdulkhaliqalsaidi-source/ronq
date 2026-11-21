"""
delivery.services

Fulfillment and carrier dispatch service operations.
"""
from __future__ import annotations
from typing import Any
from django.db import transaction
from orders.models import Order
from .carriers import get_carrier
from .models import Shipment


@transaction.atomic
def create_shipment_for_order(
    *,
    order: Order,
    carrier_name: str = "aramex",
) -> Shipment:
    """Dispatches order with the selected carrier and generates tracking info."""
    carrier = get_carrier(carrier_name)
    result = carrier.create_shipment(order)

    if not result.success:
        raise RuntimeError(result.error_message or "تعذر إنشاء الشحنة مع الناقل")

    shipment, _ = Shipment.objects.update_or_create(
        order=order,
        defaults={
            "carrier": carrier_name,
            "tracking_number": result.tracking_number,
            "label_url": result.label_url,
            "status": Shipment.Status.MANIFESTED,
            "tracking_events": carrier.get_tracking(result.tracking_number),
        },
    )
    return shipment
