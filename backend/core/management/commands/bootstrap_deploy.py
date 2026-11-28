"""Idempotent deployment bootstrap command for cloud/PaaS environments."""
from __future__ import annotations

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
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
        if not Group.objects.filter(name="مدير المتجر").exists():
            call_command("setup_roles", stdout=self.stdout)

        su_username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        su_password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "").strip()
        su_email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@rawnaq.sa").strip() or "admin@rawnaq.sa"

        if su_username and su_password:
            with transaction.atomic():
                if not User.objects.filter(username=su_username).exists():
                    User.objects.create_superuser(
                        username=su_username,
                        email=su_email,
                        password=su_password,
                    )
                    self.stdout.write(self.style.SUCCESS(f"Created initial superuser: {su_username}"))

        cfg = SeoSettings.get_solo()
        public_site_url = (
            os.environ.get("PUBLIC_SITE_URL", "").strip()
            or os.environ.get("FRONTEND_URL", "").strip()
        )
        if public_site_url:
            current = (cfg.public_base_url or "").strip()
            if not current or current == "https://rawnaq.sa":
                cfg.public_base_url = public_site_url.rstrip("/")
                cfg.save(update_fields=["public_base_url", "updated_at"])
                self.stdout.write(self.style.SUCCESS(f"Updated SeoSettings.public_base_url -> {cfg.public_base_url}"))

        seed_flag = os.environ.get("SEED_DEMO_ON_EMPTY", "").strip().lower() in {"1", "true", "yes"}
        if seed_flag and AffiliateStore.objects.count() == 0 and Product.objects.count() == 0:
            # Pause automatic post_save SEO HTTP crawls during initial bulk seeding so boot finishes quickly.
            orig_prod = cfg.audit_on_product_change
            orig_cat = cfg.audit_on_category_change
            if orig_prod or orig_cat:
                cfg.audit_on_product_change = False
                cfg.audit_on_category_change = False
                cfg.save(update_fields=["audit_on_product_change", "audit_on_category_change", "updated_at"])
            try:
                call_command("seed_beauty_catalog", stdout=self.stdout)
                self.stdout.write(self.style.SUCCESS("Seeded initial Saudi affiliate stores and catalog products."))
            finally:
                if orig_prod or orig_cat:
                    cfg.audit_on_product_change = orig_prod
                    cfg.audit_on_category_change = orig_cat
                    cfg.save(update_fields=["audit_on_product_change", "audit_on_category_change", "updated_at"])
