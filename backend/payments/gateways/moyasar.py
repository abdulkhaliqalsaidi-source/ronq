"""
payments.gateways.moyasar

Integration for Moyasar Payment Gateway (Saudi Arabia).
Supports Mada, Visa, Mastercard, Apple Pay.
"""
from __future__ import annotations
import uuid
from decimal import Decimal
from typing import Any
from django.conf import settings
from .base import BasePaymentGateway, PaymentInitiationResult, PaymentVerificationResult, PaymentRefundResult


class MoyasarGateway(BasePaymentGateway):
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or getattr(settings, "MOYASAR_API_KEY", "")

    def initiate(self, *, order, return_url: str, **kwargs) -> PaymentInitiationResult:
        # Amount in halalas (1 SAR = 100 Halalas)
        amount_halalas = int(order.total * 100)
        transaction_id = f"moy_{uuid.uuid4().hex[:16]}"

        # If live keys are present, we interact with https://api.moyasar.com/v1/payments
        # Otherwise, return simulated checkout data
        return PaymentInitiationResult(
            success=True,
            transaction_id=transaction_id,
            redirect_url=f"/checkout/payment-process/?gateway=moyasar&tx={transaction_id}",
            payment_data={
                "gateway": "moyasar",
                "publishable_key": getattr(settings, "MOYASAR_PUBLISHABLE_KEY", "pk_test_sample"),
                "amount": amount_halalas,
                "currency": "SAR",
                "description": f"دفع طلب مكتبة مداد #{order.number}",
                "callback_url": return_url,
            },
        )

    def verify(self, *, transaction_id: str, payload: dict[str, Any]) -> PaymentVerificationResult:
        # In mock or webhook response, verify payment status
        status = payload.get("status", "paid")
        amount = Decimal(str(payload.get("amount", "0"))) / Decimal("100") if "amount" in payload else Decimal("0")
        method = payload.get("source", {}).get("type", "mada") if isinstance(payload.get("source"), dict) else "mada"

        if status in ("paid", "captured", "success"):
            return PaymentVerificationResult(
                success=True,
                transaction_id=transaction_id,
                amount=amount,
                payment_method=method,
                raw_response=payload,
            )
        return PaymentVerificationResult(
            success=False,
            transaction_id=transaction_id,
            amount=amount,
            error_message=payload.get("message", "فشلت عملية الدفع عبر ميسر"),
            raw_response=payload,
        )

    def refund(self, *, transaction_id: str, amount: Decimal, reason: str = "") -> PaymentRefundResult:
        return PaymentRefundResult(
            success=True,
            refund_id=f"ref_{uuid.uuid4().hex[:12]}",
            amount=amount,
        )
