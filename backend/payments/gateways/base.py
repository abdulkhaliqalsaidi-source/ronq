"""
payments.gateways.base

Abstract base interface for all payment providers.
Enforces typed initiation, verification, and refund contracts.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Optional


@dataclass
class PaymentInitiationResult:
    success: bool
    transaction_id: str
    redirect_url: str = ""
    payment_data: dict[str, Any] = None
    error_message: str = ""


@dataclass
class PaymentVerificationResult:
    success: bool
    transaction_id: str
    amount: Decimal
    currency: str = "SAR"
    payment_method: str = ""
    raw_response: dict[str, Any] = None
    error_message: str = ""


@dataclass
class PaymentRefundResult:
    success: bool
    refund_id: str = ""
    amount: Decimal = Decimal("0.00")
    error_message: str = ""


class BasePaymentGateway(ABC):
    @abstractmethod
    def initiate(self, *, order, return_url: str, **kwargs) -> PaymentInitiationResult:
        """Starts payment with the upstream provider and returns checkout or redirect details."""
        pass

    @abstractmethod
    def verify(self, *, transaction_id: str, payload: dict[str, Any]) -> PaymentVerificationResult:
        """Verifies payment status with provider (via callback or webhook)."""
        pass

    @abstractmethod
    def refund(self, *, transaction_id: str, amount: Decimal, reason: str = "") -> PaymentRefundResult:
        """Refunds full or partial payment back to customer."""
        pass
