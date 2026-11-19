from decimal import Decimal
import logging
from celery import shared_task
import requests
from .models import CurrencyRate

logger = logging.getLogger(__name__)

FALLBACK_RATES = {
    "YER": Decimal("66.50"),
    "AED": Decimal("0.98"),
    "KWD": Decimal("0.082"),
    "QAR": Decimal("0.97"),
    "BHD": Decimal("0.10"),
    "OMR": Decimal("0.102"),
}


@shared_task
def update_currency_rates():
    """Fetch daily currency exchange rates against SAR; use fallback if API fails."""
    try:
        response = requests.get(
            "https://open.er-api.com/v6/latest/SAR",
            timeout=10,
        )
        if response.status_code == 200:
            data = response.json()
            rates = data.get("rates", {})
            for target_currency in ["YER", "AED", "KWD", "QAR", "BHD", "OMR"]:
                if target_currency in rates:
                    rate_val = Decimal(str(rates[target_currency]))
                    CurrencyRate.objects.create(
                        base_currency="SAR",
                        target_currency=target_currency,
                        rate=rate_val,
                    )
            logger.info("Successfully updated currency exchange rates.")
            return True
    except Exception as exc:
        logger.warning("Could not fetch remote currency rates: %s. Using fallback baseline.", exc)

    # Fallback creation
    for curr, rate_val in FALLBACK_RATES.items():
        CurrencyRate.objects.create(
            base_currency="SAR",
            target_currency=curr,
            rate=rate_val,
        )
    return False
