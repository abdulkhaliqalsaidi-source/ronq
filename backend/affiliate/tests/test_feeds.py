import tempfile
from decimal import Decimal

from django.core.files.base import ContentFile
from django.test import TestCase, override_settings

from affiliate.models import FeedSource, FeedSyncRun, ProductOffer
from affiliate.services import FeedImportError, sync_feed_source
from .factories import make_product, make_store


class AffiliateFeedImportTests(TestCase):
    def setUp(self):
        self.temporary_media = tempfile.TemporaryDirectory()
        override = override_settings(
            MEDIA_ROOT=self.temporary_media.name,
            PROTECTED_MEDIA_ROOT=self.temporary_media.name,
        )
        override.enable()
        self.addCleanup(override.disable)
        self.addCleanup(self.temporary_media.cleanup)
        self.product = make_product(slug="feed-match-product")
        self.store = make_store()
        self.source = FeedSource.objects.create(
            store=self.store, name="Partner export", format=FeedSource.Format.CSV,
            file="", enabled=True,
        )

    def upload_csv(self, contents):
        self.source.file.save("offers.csv", ContentFile(contents.encode("utf-8")), save=True)

    def test_dry_run_validates_without_creating_offers(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,42.50,SAR,https://shop.example/item,partner-1,true\n"
        )
        result = sync_feed_source(self.source, dry_run=True)
        self.assertEqual(result["records_valid"], 1)
        self.assertEqual(result["records_rejected"], 0)
        self.assertFalse(ProductOffer.objects.exists())
        self.assertEqual(FeedSyncRun.objects.get(pk=result["run_id"]).status, FeedSyncRun.Status.DRY_RUN)

    def test_sync_upserts_and_only_touches_price_timestamp_when_price_changes(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,42.50,SAR,https://shop.example/item,partner-1,true\n"
        )
        first = sync_feed_source(self.source)
        offer = ProductOffer.objects.get(external_offer_id="partner-1")
        original_price_timestamp = offer.price_updated_at
        self.assertEqual(first["offers_created"], 1)
        second = sync_feed_source(self.source)
        offer.refresh_from_db()
        self.assertEqual(second["offers_updated"], 1)
        self.assertEqual(offer.price_updated_at, original_price_timestamp)
        self.assertEqual(ProductOffer.objects.count(), 1)

        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url,external_offer_id,in_stock\n"
            "feed-match-product,40.00,SAR,https://shop.example/item,partner-1,true\n"
        )
        sync_feed_source(self.source)
        offer.refresh_from_db()
        self.assertEqual(offer.price_sar, Decimal("40.00"))
        self.assertGreater(offer.price_updated_at, original_price_timestamp)

    def test_non_sar_rows_are_rejected_not_converted(self):
        self.upload_csv(
            "product_slug,price_sar,currency,affiliate_url\n"
            "feed-match-product,10.00,AED,https://shop.example/item\n"
        )
        result = sync_feed_source(self.source)
        self.assertEqual(result["records_rejected"], 1)
        self.assertFalse(ProductOffer.objects.exists())

    def test_xml_with_dtd_is_rejected(self):
        self.source.format = FeedSource.Format.XML
        self.source.save(update_fields=["format"])
        self.source.file.save("offers.xml", ContentFile(b"<!DOCTYPE x [<!ENTITY y SYSTEM 'file:///etc/passwd'>]><x>&y;</x>"), save=True)
        with self.assertRaises(FeedImportError):
            sync_feed_source(self.source, dry_run=True)
