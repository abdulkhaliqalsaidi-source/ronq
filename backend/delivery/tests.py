import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from core.models import StoreBranch
from delivery.models import BranchInventory, Shipment, Zone
from delivery.services import set_branch_product_stock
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

        # Create 2 branches in Riyadh with GPS coordinates
        # Branch 1: Olaya (closer to lat=24.7136, lng=46.6753)
        self.branch_olaya = StoreBranch.objects.create(
            name="معرض العليا - الرياض",
            city="الرياض",
            address="شارع العليا العام",
            latitude=Decimal("24.713000"),
            longitude=Decimal("46.675000"),
            is_active=True,
        )
        # Branch 2: Khurais (further)
        self.branch_khurais = StoreBranch.objects.create(
            name="معرض طريق خريص - الرياض",
            city="الرياض",
            address="طريق خريص",
            latitude=Decimal("24.750000"),
            longitude=Decimal("46.780000"),
            is_active=True,
        )

        set_branch_product_stock(
            branch_id=self.branch_olaya.id,
            product_id=self.prod.id,
            quantity=5,
            shelf_location="ممر A - رف 2",
        )

    def test_nearest_branches_lookup_with_inventory(self):
        # Query near Olaya coordinates
        res = self.client.get(f"/api/v1/branches/nearest/?lat=24.7136&lng=46.6753&product_id={self.prod.id}")
        assert res.status_code == 200
        results = res.data["results"]
        assert len(results) >= 2
        # Olaya should be closer
        assert results[0]["id"] == self.branch_olaya.id
        assert results[0]["distance_km"] is not None
        assert results[0]["distance_km"] < 1.0  # within 1 km
        assert results[0]["is_in_stock"] is True
        assert results[0]["available_stock"] == 5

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

    def test_click_and_collect_order_and_pickup_confirmation(self):
        order = create_order(
            customer_name="خالد التميمي",
            phone="0508889900",
            country_code="SA",
            city="الرياض",
            region="الرياض",
            postal_code="11421",
            zone_id=self.zone.id,
            address_text="استلام من معرض العليا",
            landmark="",
            payment_method_id=self.pm.id,
            items=[{"product_id": self.prod.id, "quantity": 1}],
            fulfillment_type=Order.FulfillmentType.PICKUP,
            pickup_branch_id=self.branch_olaya.id,
        )

        assert order.fulfillment_type == Order.FulfillmentType.PICKUP
        assert order.delivery_fee == Decimal("0.00")
        assert len(order.pickup_pin) == 6

        # Attempt wrong pin -> 400
        wrong_res = self.client.post(f"/api/v1/orders/{order.number}/confirm-pickup/", {"pickup_pin": "000000"})
        assert wrong_res.status_code == 400

        # Correct pin -> 200 and Delivered
        correct_res = self.client.post(f"/api/v1/orders/{order.number}/confirm-pickup/", {"pickup_pin": order.pickup_pin})
        assert correct_res.status_code == 200

        order.refresh_from_db()
        assert order.status == OrderStatus.DELIVERED
        assert order.picked_up_at is not None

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

