import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Brand
from trade_in.models import TradeInDeviceModel, TradeInQuote


@pytest.mark.django_db
class TestTradeIn:
    def setup_method(self):
        from django.core.cache import cache
        cache.clear()
        self.client = APIClient()
        self.brand_apple = Brand.objects.create(name="أبل", name_en="Apple", slug="apple")
        self.model = TradeInDeviceModel.objects.create(
            brand=self.brand_apple,
            name="iPhone 13 Pro 128GB",
            base_value=Decimal("2000.00"),
            is_active=True,
        )

    def test_list_trade_in_models(self):
        res = self.client.get("/api/v1/trade-in/models/?brand=apple")
        assert res.status_code == 200
        data = res.data.get("results", res.data)
        assert len(data) == 1
        assert data[0]["name"] == "iPhone 13 Pro 128GB"

    def test_estimate_trade_in_flawless(self):
        res = self.client.post("/api/v1/trade-in/estimate/", {
            "customer_phone": "0556677889",
            "model_id": self.model.id,
            "screen_condition": TradeInQuote.ScreenCondition.FLAWLESS,
            "body_condition": TradeInQuote.BodyCondition.FLAWLESS,
        })
        assert res.status_code == 201
        assert Decimal(str(res.data["estimated_voucher_value"])) == Decimal("2000.00")

    def test_estimate_trade_in_cracked_screen(self):
        res = self.client.post("/api/v1/trade-in/estimate/", {
            "customer_phone": "0556677889",
            "model_id": self.model.id,
            "screen_condition": TradeInQuote.ScreenCondition.CRACKED,
            "body_condition": TradeInQuote.BodyCondition.NORMAL_WEAR,
        })
        assert res.status_code == 201
        # 2000 * 0.55 * 0.90 = 990.00
        assert Decimal(str(res.data["estimated_voucher_value"])) == Decimal("990.00")
