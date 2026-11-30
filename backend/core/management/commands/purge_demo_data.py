"""Management command to purge seeded demo catalog data while preserving real partner stores."""
from __future__ import annotations

from django.core.management.base import BaseCommand

from core.management.commands.seed_beauty_catalog import purge_demo_catalog, seed_base_taxonomy


class Command(BaseCommand):
    help = "Delete seeded demo products, offers, stores, brands, and banners while keeping categories."

    def handle(self, *args, **options) -> None:
        seed_base_taxonomy()
        counts = purge_demo_catalog()
        self.stdout.write(
            self.style.SUCCESS(
                "Purged demo data: "
                f"products={counts['products']}, offers={counts['offers']}, "
                f"stores={counts['stores']}, brands={counts['brands']}, "
                f"hero_banners={counts['hero_banners']}, promo_banners={counts['promo_banners']}"
            )
        )
