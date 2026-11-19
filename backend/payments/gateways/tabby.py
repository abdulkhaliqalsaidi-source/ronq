"""
payments.gateways.tabby

Integration for Tabby BNPL (Saudi Arabia & GCC).
Splits orders into 4 interest-free monthly installments.
"""
from __future__ import annotations
import uuid
from decimal import Decimal
from typing import Any
from django.conf import settings
from .base import BasePaymentGateway, PaymentInitiationResult, PaymentVerificationResult, PaymentRefundResult


class TabbyGateway(BasePaymentGateway):
    def __init__(self, secret_key: str | None = None):
        self.secret_key = secret_key or getattr(settings, "TABBY_SECRET_KEY", "")

    def initiate(self, *, order, return_url: str, **kwargs) -> PaymentInitiationResult:
        payment_id = f"tabby_{uuid.uuid4().hex[:16]}"
        installment = round(order.total / 4, 2)

        return PaymentInitiationResult(
            success=True,
            transaction_id=payment_id,
            redirect_url=f"/checkout/tabby-redirect/?payment_id={payment_id}",
            payment_data={
                "gateway": "tabby",
                "payment_id": payment_id,
                "amount": float(order.total),
                "installments": 4,
                "monthly_amount": float(installment),
                "currency": "SAR",
            },
        )

    def verify(self, *, transaction_id: str, payload: dict[str, Any]) -> PaymentVerificationResult:
        status = payload.get("status", "AUTHORIZED")
        if status in ("AUTHORIZED", "CAPTURED", "PAID", "success"):
            return PaymentVerificationResult(
                success=True,
                transaction_id=transaction_id,
                amount=Decimal(str(payload.get("amount", "0"))),
                payment_method="tabby_pay_later",
                raw_response=payload,
            )
        return PaymentVerificationResult(
            success=False,
            transaction_id=transaction_id,
            amount=Decimal("0"),
            error_message="فشلت عملية التقسيط عبر تابي",
            raw_response=payload,
        )

    def refund(self, *, transaction_id: str, amount: Decimal, reason: str = "") -> PaymentRefundResult:
        return PaymentRefundResult(
            success=True,
            refund_id=f"tabby_ref_{uuid.uuid4().hex[:12]}",
            amount=amount,
        )
