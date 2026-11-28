import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from customers.models import Customer
from loyalty.models import JarirDiscountCard
from loyalty.services import calculate_jdc_book_discount, issue_or_get_jdc


@pytest.mark.django_db
class TestLoyalty:
    def setup_method(self):
        self.client = APIClient()
        self.customer = Customer.objects.create(name="بندر الشمري", phone="+966509988776")
        self.card = issue_or_get_jdc(self.customer)

        self.cat_books = Category.objects.create(name="كتب", slug="books")
        self.cat_phones = Category.objects.create(name="جوالات", slug="phones")
        self.book = Product.objects.create(
            name="رواية قواعد العشق الأربعون",
            slug="forty-rules-of-love",
            category=self.cat_books,
            price=Decimal("60.00"),
            item_type=Product.ItemType.BOOK,
        )
        self.phone = Product.objects.create(
            name="شاحن آيفون سريع",
            slug="fast-charger",
            category=self.cat_phones,
            price=Decimal("100.00"),
            item_type=Product.ItemType.PHYSICAL,
        )

    def test_query_jdc_by_phone(self):
        from django.contrib.auth import get_user_model
        # Anonymous request blocked
        anon_res = self.client.get("/api/v1/loyalty/card/?phone=0509988776")
        assert anon_res.status_code == 401

        user = get_user_model().objects.create_user(username="+966509988776")
        self.client.force_authenticate(user=user)
        res = self.client.get("/api/v1/loyalty/card/?phone=0509988776")
        assert res.status_code == 200
        assert res.data["card_number"].startswith("JDC")
        assert res.data["discount_rate_books"] == "10.00"

    def test_issue_new_card(self):
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.create_user(username="+966501122445")
        self.client.force_authenticate(user=user)
        res = self.client.post("/api/v1/loyalty/card/issue/", {
            "name": "سعد القرني",
            "phone": "0501122445",
        })
        assert res.status_code == 201
        assert res.data["card_number"].startswith("JDC")
        assert res.data["barcode"].startswith("628100")

    def test_calculate_book_discount_only(self):
        items = [
            {"product_id": self.book.id, "price": "60.00", "quantity": 2},  # 120 SAR books
            {"product_id": self.phone.id, "price": "100.00", "quantity": 1},  # 100 SAR non-book
        ]
        discount = calculate_jdc_book_discount(self.customer, items)
        # 10% on 120 = 12.00 SAR (non-book items excluded)
        assert discount == Decimal("12.00")
