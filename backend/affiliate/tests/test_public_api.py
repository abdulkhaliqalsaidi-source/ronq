from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from affiliate.models import ClickLog
from .factories import make_offer, make_product, make_store


class AffiliatePublicApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.product = make_product(slug="offers-product", price="900.00")
        self.store = make_store()

    def test_offers_are_sorted_and_return_redirect_paths(self):
        expensive = make_offer(product=self.product, store=self.store, price="80.00", url="https://shop.example/80")
        cheap = make_offer(product=self.product, store=self.store, price="10.00", url="https://shop.example/10")
        url = f"/api/v1/products/{self.product.slug}/offers/"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data["offers"]], [cheap.pk, expensive.pk])
        self.assertEqual(response.data["offers"][0]["redirect_url"], f"/go/{cheap.pk}")
        self.assertEqual(response.data["currency"], "SAR")

    def test_product_list_contains_batched_fresh_offer_summary(self):
        make_offer(product=self.product, store=self.store, price="12.50")
        response = self.client.get("/api/v1/products/")
        row = next(item for item in response.data["results"] if item["id"] == self.product.pk)
        self.assertEqual(row["affiliate_summary"], {"best_price_sar": "12.50", "offer_count": 1})

    def test_redirect_ignores_user_destination_and_records_click(self):
        offer = make_offer(product=self.product, store=self.store)
        offer.last_synced_at = timezone.now()
        offer.save(update_fields=["last_synced_at"])
        response = self.client.get(f"/go/{offer.pk}?destination=https://evil.example")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "https://shop.example/item")
        self.assertEqual(ClickLog.objects.filter(offer=offer).count(), 1)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")
        self.assertEqual(response["Cache-Control"], "no-store")

    def test_stale_inactive_or_out_of_stock_offer_does_not_redirect(self):
        offer = make_offer(product=self.product, store=self.store, in_stock=False)
        offer.last_synced_at = timezone.now()
        offer.save(update_fields=["last_synced_at"])
        response = self.client.get(f"/go/{offer.pk}")
        self.assertEqual(response.status_code, 410)
        self.assertFalse(ClickLog.objects.filter(offer=offer).exists())

    def test_click_storage_failure_fails_closed(self):
        from unittest.mock import patch
        offer = make_offer(product=self.product, store=self.store)
        offer.last_synced_at = timezone.now()
        offer.save(update_fields=["last_synced_at"])
        with patch("affiliate.views.record_offer_click", side_effect=RuntimeError("database unavailable")):
            response = self.client.get(f"/go/{offer.pk}")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow")

    def test_unsafe_host_does_not_redirect(self):
        offer = make_offer(product=self.product, store=self.store, url="https://evil.example/item")
        offer.last_synced_at = timezone.now()
        offer.save(update_fields=["last_synced_at"])
        self.assertEqual(self.client.get(f"/go/{offer.pk}").status_code, 410)
