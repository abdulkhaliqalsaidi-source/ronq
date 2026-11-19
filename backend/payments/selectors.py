"""
payments.selectors — Read operations for payment methods and transactions.
"""
from typing import Sequence
from django.db.models import QuerySet
from .models import PaymentMethod


def get_available_payment_methods(country_code: str = "") -> list[PaymentMethod]:
    """
    Return active payment methods available for the given country.
    Excludes methods where country_code is in blocked_countries.
    If allowed_countries is non-empty, requires country_code in allowed_countries.
    """
    country = (country_code or "").strip().upper()
    qs = PaymentMethod.objects.filter(is_active=True).order_by("sort_order", "name")

    available: list[PaymentMethod] = []
    for method in qs:
        # Check blocked countries
        if country and method.blocked_countries and country in [c.upper() for c in method.blocked_countries]:
            continue
        # Check allowed countries constraint
        if country and method.allowed_countries:
            allowed_upper = [c.upper() for c in method.allowed_countries]
            if country not in allowed_upper:
                continue
        available.append(method)

    return available
