"""Idempotent deployment bootstrap command for cloud/PaaS environments."""
from __future__ import annotations

import os

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from affiliate.models import AffiliateStore
from catalog.models import Product
from seo.models import SeoSettings

User = get_user_model()


class Command(BaseCommand):
    help = "Initialize roles, optional admin user, SEO public URL, and initial demo Saudi catalog when empty."

    def handle(self, *args, **options):
        call_command("setup_roles", stdout=self.stdout)

        su_username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        su_password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "").strip()
        su_email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@rawnaq.sa").strip() or "admin@rawnaq.sa"

        if su_username and su_password:
            with transaction.atomic():
                existing = User.objects.filter(username=su_username).first()
                if existing is None:
                    User.objects.create_superuser(
                        username=su_username,
                        email=su_email,
                        password=su_password,
                    )
                    self.stdout.write(self.style.SUCCESS(f"Created initial superuser: {su_username}"))

        public_site_url = (
            os.environ.get("PUBLIC_SITE_URL", "").strip()
            or os.environ.get("FRONTEND_URL", "").strip()
        )
        if public_site_url:
            cfg = SeoSettings.get_solo()
            current = (cfg.public_base_url or "").strip()
            if not current or current == "https://rawnaq.sa":
                cfg.public_base_url = public_site_url.rstrip("/")
                cfg.save(update_fields=["public_base_url", "updated_at"])
                self.stdout.write(self.style.SUCCESS(f"Updated SeoSettings.public_base_url -> {cfg.public_base_url}"))

        seed_flag = os.environ.get("SEED_DEMO_ON_EMPTY", "").strip().lower() in {"1", "true", "yes"}
        if seed_flag and AffiliateStore.objects.count() == 0 and Product.objects.count() == 0:
            call_command("seed_beauty_catalog", stdout=self.stdout)
            self.stdout.write(self.style.SUCCESS("Seeded initial Saudi affiliate stores and catalog products."))
