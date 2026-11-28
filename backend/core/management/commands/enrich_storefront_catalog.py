"""Populate CMS hero/promo banners, official brands, subcategories, and localized titles."""
from django.core.management.base import BaseCommand

from catalog.services import enrich_storefront_catalog


class Command(BaseCommand):
    help = "تجهيز وتغذية واجهة المتجر بالبنرات والماركات والأقسام الفرعية والترجمات الإنجليزية"

    def handle(self, *args, **options) -> None:
        summary = enrich_storefront_catalog()
        self.stdout.write(
            self.style.SUCCESS(
                "تم تجهيز واجهة المتجر بنجاح: "
                f"{summary['hero_banners']} بنر رئيسي، "
                f"{summary['promo_banners']} بنر ترويجي، "
                f"{summary['brands']} علامة تجارية، "
                f"{summary['subcategories']} قسم فرعي، "
                f"تحديث {summary['updated_products']} منتج، "
                f"وإضافة {summary['reviews_created']} تقييم مؤكد."
            )
        )
