import pytest
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient
from promotions.models import Coupon, BankBinPromotion


@pytest.mark.django_db
class TestPromotions:
    def setup_method(self):
        self.client = APIClient()
        now = timezone.now()
        self.coupon_pct = Coupon.objects.create(
            code="JARIR10",
            discount_type=Coupon.DiscountType.PERCENTAGE,
            discount_value=Decimal("10.00"),
            min_order_amount=Decimal("100.00"),
            max_discount=Decimal("50.00"),
            is_active=True,
            valid_from=now - timedelta(days=1),
            valid_until=now + timedelta(days=7),
        )
        self.bank_promo = BankBinPromotion.objects.create(
            name="عرض مصرف الراجحي",
            bank_name="Al Rajhi Bank",
            bin_prefixes=["458838", "588845"],
            discount_percentage=Decimal("15.00"),
            max_discount=Decimal("75.00"),
            min_spend=Decimal("200.00"),
            is_active=True,
        )

    def test_coupon_preview_valid(self):
        res = self.client.post("/api/v1/promotions/coupon/preview/", {
            "code": "JARIR10",
            "subtotal": "300.00",
        })
        assert res.status_code == 200
        # 10% of 300 = 30.00
        assert Decimal(str(res.data["discount_amount"])) == Decimal("30.00")
        assert Decimal(str(res.data["new_subtotal"])) == Decimal("270.00")

    def test_coupon_preview_capped_by_max_discount(self):
        res = self.client.post("/api/v1/promotions/coupon/preview/", {
            "code": "JARIR10",
            "subtotal": "1000.00",
        })
        assert res.status_code == 200
        # 10% of 1000 = 100, capped at max_discount 50
        assert Decimal(str(res.data["discount_amount"])) == Decimal("50.00")
        assert Decimal(str(res.data["new_subtotal"])) == Decimal("950.00")

    def test_coupon_preview_below_min_amount(self):
        res = self.client.post("/api/v1/promotions/coupon/preview/", {
            "code": "JARIR10",
            "subtotal": "50.00",
        })
        assert res.status_code == 400
        assert "الحد الأدنى" in res.data["detail"]

    def test_bank_bin_check(self):
        res = self.client.post("/api/v1/promotions/bank-promotions/check/", {
            "bin": "45883812",
            "subtotal": "400.00",
        })
        assert res.status_code == 200
        assert res.data["eligible"] is True
        # 15% of 400 = 60.00 (under 75 cap)
        assert Decimal(str(res.data["discount_amount"])) == Decimal("60.00")
