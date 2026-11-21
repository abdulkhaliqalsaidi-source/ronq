import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from delivery.models import Shipment, Zone
from orders.models import Order, OrderStatus
from orders.services import create_order
from payments.models import PaymentMethod


@pytest.mark.django_db
class TestDeliveryAndFulfillment:
    def setup_method(self):
        self.client = APIClient()
        self.cat = Category.objects.create(name="أجهزة ذكية", slug="smart-devices")
        self.prod = Product.objects.create(
            name="آيباد آير M2",
            slug="ipad-air-m2",
            category=self.cat,
            price=Decimal("2799.00"),
            stock_quantity=20,
        )
        self.zone = Zone.objects.create(name="الرياض", country_code="SA", delivery_fee=Decimal("20.00"), is_active=True)
        self.pm = PaymentMethod.objects.create(name="عند الاستلام", type=PaymentMethod.Type.COD, is_active=True)

    def test_dispatch_shipment_with_carrier(self):
        order = create_order(
            customer_name="سليمان",
            phone="0507778899",
            country_code="SA",
            city="الرياض",
            region="الرياض",
            postal_code="11421",
            zone_id=self.zone.id,
            address_text="حي الملز",
            landmark="",
            payment_method_id=self.pm.id,
            items=[{"product_id": self.prod.id, "quantity": 1}],
        )

        res = self.client.post(f"/api/v1/orders/{order.number}/dispatch/", {"carrier": "aramex"})
        assert res.status_code == 201
        assert res.data["carrier"] == "aramex"
        assert res.data["tracking_number"].startswith("ARX")

        track_res = self.client.get(f"/api/v1/orders/{order.number}/track-shipment/")
        assert track_res.status_code == 200
        assert len(track_res.data["events"]) >= 1

    def test_yemen_delivery_zones_and_filtering(self):
        from delivery.models import YemenDeliveryZone
        YemenDeliveryZone.objects.create(
            city_ar="صنعاء",
            city_en="Sanaa",
            zone_code="YE-SAN-TEST",
            fee_sar=Decimal("85.00"),
            min_days=7,
            max_days=14,
            carrier="DHL",
        )
        Zone.objects.create(
            name="صنعاء - DHL",
            country_code="YE",
            delivery_fee=Decimal("85.00"),
            is_active=True,
        )

        # GET /api/v1/delivery-zones/yemen/
        res = self.client.get("/api/v1/delivery-zones/yemen/")
        assert res.status_code == 200
        assert any(z["zone_code"] == "YE-SAN-TEST" for z in res.data["results"] if "results" in res.data) or any(z["zone_code"] == "YE-SAN-TEST" for z in res.data)

        # GET /api/v1/delivery-zones/?country=YE
        res_country = self.client.get("/api/v1/delivery-zones/?country=YE")
        assert res_country.status_code == 200
        items = res_country.data["results"] if "results" in res_country.data else res_country.data
        assert all(item["country_code"] == "YE" for item in items)

