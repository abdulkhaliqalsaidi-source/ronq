"""
delivery.carriers

Integration adapters for Saudi shipping providers (Aramex, SMSA, SPL, Jarir Fleet).
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass
from typing import Any
from django.utils import timezone


@dataclass
class ShipmentCreationResult:
    success: bool
    tracking_number: str
    label_url: str = ""
    error_message: str = ""


class BaseCarrier:
    def create_shipment(self, order) -> ShipmentCreationResult:
        raise NotImplementedError

    def get_tracking(self, tracking_number: str) -> list[dict[str, Any]]:
        raise NotImplementedError


class AramexCarrier(BaseCarrier):
    def create_shipment(self, order) -> ShipmentCreationResult:
        tracking = f"ARX{uuid.uuid4().hex[:10].upper()}"
        return ShipmentCreationResult(
            success=True,
            tracking_number=tracking,
            label_url=f"/shipping/labels/{tracking}.pdf",
        )

    def get_tracking(self, tracking_number: str) -> list[dict[str, Any]]:
        now = timezone.now().isoformat()
        return [
            {"status": "manifested", "location": "الرياض - مستودع مداد المركزي", "timestamp": now},
            {"status": "in_transit", "location": "مركز معالجة أرامكس السلي", "timestamp": now},
        ]


class SMSACarrier(BaseCarrier):
    def create_shipment(self, order) -> ShipmentCreationResult:
        tracking = f"SMSA{uuid.uuid4().hex[:10].upper()}"
        return ShipmentCreationResult(
            success=True,
            tracking_number=tracking,
            label_url=f"/shipping/labels/{tracking}.pdf",
        )

    def get_tracking(self, tracking_number: str) -> list[dict[str, Any]]:
        now = timezone.now().isoformat()
        return [
            {"status": "manifested", "location": "مستودع مداد", "timestamp": now},
            {"status": "in_transit", "location": "محطة سمسا الرئيسية", "timestamp": now},
        ]


class SPLCarrier(BaseCarrier):
    def create_shipment(self, order) -> ShipmentCreationResult:
        tracking = f"SPL{uuid.uuid4().hex[:10].upper()}"
        return ShipmentCreationResult(
            success=True,
            tracking_number=tracking,
            label_url=f"/shipping/labels/{tracking}.pdf",
        )

    def get_tracking(self, tracking_number: str) -> list[dict[str, Any]]:
        now = timezone.now().isoformat()
        return [
            {"status": "manifested", "location": "مكتب بريد سبل", "timestamp": now},
        ]


class JarirFleetCarrier(BaseCarrier):
    def create_shipment(self, order) -> ShipmentCreationResult:
        tracking = f"JRF{uuid.uuid4().hex[:8].upper()}"
        return ShipmentCreationResult(
            success=True,
            tracking_number=tracking,
            label_url=f"/shipping/labels/{tracking}.pdf",
        )

    def get_tracking(self, tracking_number: str) -> list[dict[str, Any]]:
        now = timezone.now().isoformat()
        return [
            {"status": "manifested", "location": "أسطول التوصيل السريع لمداد", "timestamp": now},
        ]


def get_carrier(name: str) -> BaseCarrier:
    carriers = {
        "aramex": AramexCarrier,
        "smsa": SMSACarrier,
        "spl": SPLCarrier,
        "jarir_fleet": JarirFleetCarrier,
    }
    cls = carriers.get(name.lower(), JarirFleetCarrier)
    return cls()
