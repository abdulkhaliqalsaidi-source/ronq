"""
returns.services

Business logic for RMA return requests and ZATCA-compliant credit notes.
"""
from __future__ import annotations
import secrets
from decimal import Decimal
from typing import Any, List
from django.db import transaction
from django.utils import timezone
from orders.models import Order, OrderItem
from .models import CreditNote, ReturnItem, ReturnRequest


@transaction.atomic
def submit_return_request(
    *,
    order: Order,
    reason: str,
    items_data: List[dict[str, Any]],  # [{"order_item_id": int, "quantity": int, "reason_detail": ""}]
    refund_method: str = "original_payment",
    customer_notes: str = "",
) -> ReturnRequest:
    """Creates a new RMA return request for a delivered or confirmed order."""
    rma = ReturnRequest.objects.create(
        order=order,
        customer=order.customer,
        reason=reason,
        refund_method=refund_method,
        customer_notes=customer_notes,
        status=ReturnRequest.Status.PENDING,
    )

    for item_info in items_data:
        order_item = OrderItem.objects.get(pk=item_info["order_item_id"], order=order)
        qty = item_info.get("quantity", 1)
        if qty > order_item.quantity:
            raise ValueError(f"الكمية المسترجعة ({qty}) أكبر من الكمية المشتراة ({order_item.quantity})")

        ReturnItem.objects.create(
            return_request=rma,
            order_item=order_item,
            quantity=qty,
            reason_detail=item_info.get("reason_detail", ""),
        )

    return rma


@transaction.atomic
def process_return_refund(
    *,
    return_request: ReturnRequest,
    admin_notes: str = "",
) -> CreditNote:
    """
    Approves return, generates ZATCA credit note, and updates return status to REFUNDED.
    """
    total_refund = Decimal("0.00")
    for item in return_request.items.select_related("order_item"):
        total_refund += item.order_item.unit_price * item.quantity

    vat_refund = round(total_refund * Decimal("15.00") / Decimal("115.00"), 2)

    alphabet = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"
    cn_number = f"CN-{''.join(secrets.choice(alphabet) for _ in range(7))}"

    from orders.zatca import generate_zatca_tlv_base64
    zatca_qr = generate_zatca_tlv_base64(
        seller_name="مكتبة مداد - شركة مداد للتسويق",
        vat_number="310000000000003",
        timestamp_iso=timezone.now().isoformat(),
        total_amount=f"{total_refund:.2f}",
        vat_amount=f"{vat_refund:.2f}",
    )

    credit_note = CreditNote.objects.create(
        return_request=return_request,
        credit_note_number=cn_number,
        amount=total_refund,
        vat_amount=vat_refund,
        zatca_qr_base64=zatca_qr,
    )

    return_request.status = ReturnRequest.Status.REFUNDED
    return_request.admin_notes = admin_notes
    return_request.save(update_fields=["status", "admin_notes", "updated_at"])

    # If original payment was online, trigger refund gateway
    if return_request.refund_method == ReturnRequest.RefundMethod.ORIGINAL_PAYMENT:
        last_tx = return_request.order.transactions.filter(status="paid").first()
        if last_tx:
            from payments.gateways import get_payment_gateway
            try:
                gw = get_payment_gateway(last_tx.gateway)
                gw.refund(transaction_id=last_tx.transaction_id, amount=total_refund, reason="إرجاع طلب")
            except Exception:
                pass

    return credit_note
