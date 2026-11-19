"""
payments.services

Core payment processing, initiation, webhook processing, and transaction lifecycle.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Any
from django.db import transaction
from orders.models import Order, OrderStatus
from .gateways import get_payment_gateway
from .models import PaymentTransaction


@transaction.atomic
def initiate_order_payment(
    *,
    order: Order,
    gateway_name: str,
    return_url: str,
    extra_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Initializes an online payment session for the given order and creates a PaymentTransaction.
    """
    gateway = get_payment_gateway(gateway_name)
    extra_params = extra_params or {}
    result = gateway.initiate(order=order, return_url=return_url, **extra_params)

    if not result.success:
        raise RuntimeError(result.error_message or "تعذر إنشاء جلسة الدفع")

    tx = PaymentTransaction.objects.create(
        order=order,
        gateway=gateway_name,
        transaction_id=result.transaction_id,
        amount=order.total,
        currency=order.currency_code,
        status=PaymentTransaction.Status.INITIATED,
        raw_response=result.payment_data or {},
    )

    return {
        "transaction_id": tx.transaction_id,
        "redirect_url": result.redirect_url,
        "payment_data": result.payment_data,
    }


@transaction.atomic
def process_payment_notification(
    *,
    gateway_name: str,
    transaction_id: str,
    payload: dict[str, Any],
) -> PaymentTransaction:
    """
    Processes webhook or callback verification from a payment gateway.
    Updates transaction, order payment_status, and advances order state machine.
    """
    gateway = get_payment_gateway(gateway_name)
    verification = gateway.verify(transaction_id=transaction_id, payload=payload)

    tx = (
        PaymentTransaction.objects.select_for_update()
        .filter(transaction_id=transaction_id)
        .first()
    )
    if not tx:
        raise ValueError(f"لم يُعثر على معاملة دفع بالمعرّف: {transaction_id}")

    order = Order.objects.select_for_update().get(pk=tx.order_id)

    if verification.success:
        tx.status = PaymentTransaction.Status.PAID
        tx.payment_method_type = verification.payment_method
        tx.raw_response = verification.raw_response or payload
        tx.save(update_fields=["status", "payment_method_type", "raw_response"])

        order.payment_status = "paid"
        order.save(update_fields=["payment_status"])

        # Auto-confirm paid order if currently in NEW status
        if order.status == OrderStatus.NEW:
            order.transition_to(
                OrderStatus.CONFIRMED,
                note=f"تم سداد الطلب بنجاح عبر بوابة {gateway_name} (معاملة: {transaction_id})",
            )
    else:
        tx.status = PaymentTransaction.Status.FAILED
        tx.error_message = verification.error_message
        tx.raw_response = verification.raw_response or payload
        tx.save(update_fields=["status", "error_message", "raw_response"])

    return tx
