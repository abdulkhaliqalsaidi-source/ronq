"""
customers.models

Design decisions:
- No password/email: guest checkout is supported.
- Phone is the unique identifier; name can be updated per order.
- International phone numbers use E.164; Saudi local numbers remain accepted for old customers.
"""
import re
import unicodedata
from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone


SAUDI_PHONE_RE = re.compile(r"^(?:(?:\+?966)|0)?5\d{8}$")
E164_PHONE_RE = re.compile(r"^\+[1-9]\d{6,14}$")


def normalize_international_phone(value: str, country_code: str | None = None) -> str:
    """Return an E.164 phone number, allowing Saudi national format for compatibility."""
    raw = "".join(
        str(unicodedata.digit(char)) if char.isdigit() else char
        for char in (value or "")
    )
    cleaned = re.sub(r"[\s().-]", "", raw)
    if cleaned.startswith("00"):
        cleaned = f"+{cleaned[2:]}"

    if E164_PHONE_RE.fullmatch(cleaned):
        return cleaned

    if (country_code or "").upper() == "SA":
        national = cleaned
        if national.startswith("+966"):
            national = national[4:]
        elif national.startswith("966"):
            national = national[3:]
        elif national.startswith("0"):
            national = national[1:]
        if re.fullmatch(r"5\d{8}", national):
            return f"+966{national}"

    if (country_code or "").upper() == "YE":
        national = cleaned
        if national.startswith("+967"):
            national = national[4:]
        elif national.startswith("967"):
            national = national[3:]
        elif national.startswith("0"):
            national = national[1:]
        if re.fullmatch(r"7\d{8}", national):
            return f"+967{national}"

    raise ValidationError("أدخل رقم الهاتف بصيغته الدولية مع رمز الدولة، مثل ‎+9665XXXXXXXX أو ‎+9677XXXXXXXX")


def normalize_saudi_phone(value: str) -> str:
    """Backward-compatible name used by older auth and order code."""
    return normalize_international_phone(value, country_code="SA")


def saudi_phone_variants(value: str) -> set[str]:
    """Match canonical international phones and legacy Saudi/Yemeni storage formats."""
    try:
        canonical = normalize_international_phone(value, country_code="SA")
    except ValidationError:
        try:
            canonical = normalize_international_phone(value, country_code="YE")
        except ValidationError:
            canonical = value
    if canonical.startswith("+966"):
        national = canonical[4:]
        return {canonical, canonical[1:], national, f"0{national}"}
    if canonical.startswith("+967"):
        national = canonical[4:]
        return {canonical, canonical[1:], national, f"0{national}"}
    return {canonical}


def validate_international_phone(value: str):
    """Validate phone number according to international E.164 or national formats."""
    normalize_international_phone(value, country_code="SA")


# Historical validator path retained for existing migrations
validate_yemeni_phone = validate_international_phone


class Customer(models.Model):
    """
    Represents a guest customer identified by phone number.
    Created or updated on every order (upsert by phone).
    """

    phone = models.CharField(
        "رقم الهاتف", max_length=20, unique=True,
        validators=[validate_international_phone]
    )
    name = models.CharField("الاسم", max_length=120)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)

    class Meta:
        verbose_name = "عميل"
        verbose_name_plural = "العملاء"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.phone})"

    @classmethod
    def get_or_create_by_phone(cls, phone: str, name: str):
        """
        Upsert: if phone exists update name, else create new.
        Returns (customer, created).
        """
        customer, created = cls.objects.get_or_create(
            phone=phone,
            defaults={"name": name},
        )
        if not created and customer.name != name:
            customer.name = name
            customer.save(update_fields=["name"])
        return customer, created


class PhoneLoginChallenge(models.Model):
    """Short-lived, single-use verification code for phone sign-in."""

    phone = models.CharField("رقم الهاتف", max_length=20, db_index=True)
    code_hash = models.CharField("رمز التحقق المشفّر", max_length=128)
    created_at = models.DateTimeField("تاريخ الإنشاء", auto_now_add=True)
    expires_at = models.DateTimeField("ينتهي في")
    used_at = models.DateTimeField("استخدم في", null=True, blank=True)
    attempts = models.PositiveSmallIntegerField("محاولات التحقق", default=0)

    class Meta:
        verbose_name = "رمز دخول بالهاتف"
        verbose_name_plural = "رموز الدخول بالهاتف"
        ordering = ["-created_at"]

    def __str__(self):
        return f"رمز دخول {self.phone} — {self.created_at:%Y-%m-%d %H:%M}"

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at
