from .base import (
    BasePaymentGateway,
    PaymentInitiationResult,
    PaymentVerificationResult,
    PaymentRefundResult,
)
from .moyasar import MoyasarGateway
from .tamara import TamaraGateway
from .tabby import TabbyGateway


def get_payment_gateway(name: str) -> BasePaymentGateway:
    gateways = {
        "moyasar": MoyasarGateway,
        "tamara": TamaraGateway,
        "tabby": TabbyGateway,
    }
    gateway_cls = gateways.get(name.lower())
    if not gateway_cls:
        raise ValueError(f"بوابة الدفع غير معروفة: {name}")
    return gateway_cls()
