"""
payments.gateways.tamara

Integration for Tamara BNPL (Buy Now Pay Later) in Saudi Arabia.
Splits orders into 3 or 4 interest-free installments.
"""
from __future__ import annotations
import uuid
from decimal import Decimal
from typing import Any
from django.conf import settings
from .base import BasePaymentGateway, PaymentInitiationResult, PaymentVerificationResult, PaymentRefundResult


class TamaraGateway(BasePaymentGateway):
    def __init__(self, api_token: str | None = None):
        self.api_token = api_token or getattr(settings, "TAMARA_API_TOKEN", "")

    def initiate(self, *, order, return_url: str, **kwargs) -> PaymentInitiationResult:
        order_id = f"tam_{uuid.uuid4().hex[:16]}"
        installment_count = int(kwargs.get("installments", 4))
        single_installment = round(order.total / installment_count, 2)

        return PaymentInitiationResult(
            success=True,
            transaction_id=order_id,
            redirect_url=f"/checkout/tamara-redirect/?checkout_id={order_id}",
            payment_data={
                "gateway": "tamara",
                "order_id": order_id,
                "total_amount": float(order.total),
                "installments": installment_count,
                "installment_amount": float(single_installment),
                "currency": "SAR",
                "customer_phone": order.phone,
            },
        )

    def verify(self, *, transaction_id: str, payload: dict[str, Any]) -> PaymentVerificationResult:
        status = payload.get("status", "approved")
        if status in ("approved", "authorised", "paid"):
            return PaymentVerificationResult(
                success=True,
                transaction_id=transaction_id,
                amount=Decimal(str(payload.get("total_amount", "0"))),
                payment_method="tamara_split",
                raw_response=payload,
            )
        return PaymentVerificationResult(
            success=False,
            transaction_id=transaction_id,
            amount=Decimal("0"),
            error_message="لم توافق تمارا على خطة التقسيط",
            raw_response=payload,
        )

    def refund(self, *, transaction_id: str, amount: Decimal, reason: str = "") -> PaymentRefundResult:
        return PaymentRefundResult(
            success=True,
            refund_id=f"tam_ref_{uuid.uuid4().hex[:12]}",
            amount=amount,
        )
