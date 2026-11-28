from decimal import Decimal
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from affiliate.models import AffiliateStore, ProductOffer
from .factories import make_offer, make_product, make_store


class AffiliateModelTests(TestCase):
    def test_store_programs_remain_distinct_by_network(self):
        first = make_store(slug="shop-admitad")
        second = AffiliateStore.objects.create(
            name=first.name, slug="shop-direct", merchant_key=first.merchant_key,
            network=AffiliateStore.Network.DIRECT, website_url=first.website_url,
        )
        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(first.merchant_key, second.merchant_key)

    def test_offer_uses_separate_sar_price_and_computes_identity(self):
        product = make_product(price="999.00")
        product.refresh_from_db()
        offer = make_offer(product=product, price="39.95")
        offer.refresh_from_db()
        self.assertEqual(product.price, Decimal("999.00"))
        self.assertEqual(offer.price_sar, Decimal("39.95"))
        self.assertEqual(len(offer.offer_identity), 64)
        self.assertIsNotNone(offer.price_updated_at)

    def test_variant_must_belong_to_product(self):
        product = make_product(slug="owner-product")
        other_product = make_product(name="Other", slug="other-product")
        variant = other_product.variants.create(title="Blue", sku="OTHER-BLUE")
        offer = ProductOffer(
            product=product, variant=variant, store=make_store(),
            affiliate_url="https://shop.example/item", price_sar=Decimal("15.00"),
        )
        with self.assertRaises(ValidationError):
            offer.clean()

    def test_negative_price_is_rejected_by_database(self):
        product = make_product(slug="negative-price-product")
        store = make_store()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProductOffer.objects.create(
                product=product, store=store, affiliate_url="https://shop.example/item",
                price_sar=Decimal("-1.00"),
            )

    def test_active_identity_is_unique_but_can_be_reactivated_after_deactivation(self):
        product = make_product(slug="identity-product")
        store = make_store()
        make_offer(product=product, store=store, url="https://shop.example/same", external_offer_id="SKU-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_offer(product=product, store=store, url="https://shop.example/other", external_offer_id="SKU-1")
        ProductOffer.objects.filter(product=product, store=store).update(is_active=False)
        reactivated = make_offer(product=product, store=store, url="https://shop.example/same", external_offer_id="SKU-1")
        self.assertTrue(reactivated.is_active)

    def test_freshness_uses_configured_store_window(self):
        store = make_store()
        store.price_freshness_hours = 1
        store.save(update_fields=["price_freshness_hours"])
        offer = make_offer(store=store)
        offer.last_synced_at = timezone.now()
        self.assertFalse(offer.is_stale())
        offer.last_synced_at = timezone.now() - timedelta(hours=2)
        self.assertTrue(offer.is_stale())

    def test_store_freshness_window_must_be_positive(self):
        store = make_store()
        store.price_freshness_hours = 0
        with self.assertRaises(ValidationError):
            store.full_clean()
