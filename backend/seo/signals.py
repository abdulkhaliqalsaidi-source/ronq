from __future__ import annotations

import logging
import threading
from contextlib import contextmanager

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from catalog.models import Category, Product
from seo.models import BlogArticle

logger = logging.getLogger(__name__)
_signal_state = threading.local()


@contextmanager
def pause_auto_seo_audits():
    """Temporarily suppress per-save SEO audit triggers inside the current thread."""
    depth = getattr(_signal_state, "pause_depth", 0)
    _signal_state.pause_depth = depth + 1
    try:
        yield
    finally:
        _signal_state.pause_depth = max(0, getattr(_signal_state, "pause_depth", 1) - 1)


def _audits_paused() -> bool:
    return getattr(_signal_state, "pause_depth", 0) > 0


def _schedule_trigger(trigger_type: str, target_scope: str, target_url: str, scan_key: str) -> None:
    try:
        from seo.services import enqueue_seo_audit

        enqueue_seo_audit(
            trigger_type=trigger_type,
            target_scope=target_scope,
            target_url=target_url,
            scan_key=scan_key,
            immediate=False,
            respect_rate_limit=True,
        )
    except Exception:
        logger.debug("Skipped automatic SEO audit trigger for %s", target_url, exc_info=True)


@receiver(post_save, sender=Product)
def seo_audit_on_product_save(sender, instance: Product, created: bool, **kwargs) -> None:
    if _audits_paused() or not instance.is_active or not instance.slug:
        return
    try:
        from seo.models import SeoSettings

        settings_obj = SeoSettings.get_solo()
        if not settings_obj.audit_on_product_change:
            return
    except Exception:
        return
    trigger = "product_added" if created else "product_updated"
    target_url = f"/product/{instance.slug}"
    transaction.on_commit(
        lambda: _schedule_trigger(trigger, "single_url", target_url, f"product:{instance.pk}")
    )


@receiver(post_save, sender=Category)
def seo_audit_on_category_save(sender, instance: Category, created: bool, **kwargs) -> None:
    if _audits_paused() or not instance.is_active or not instance.slug:
        return
    try:
        from seo.models import SeoSettings

        settings_obj = SeoSettings.get_solo()
        if not settings_obj.audit_on_category_change:
            return
    except Exception:
        return
    target_url = f"/category/{instance.slug}"
    transaction.on_commit(
        lambda: _schedule_trigger("category_updated", "single_url", target_url, f"category:{instance.pk}")
    )


@receiver(post_save, sender=BlogArticle)
def seo_audit_on_article_save(sender, instance: BlogArticle, created: bool, **kwargs) -> None:
    if _audits_paused() or not instance.is_published or not instance.slug:
        return
    try:
        from seo.models import SeoSettings

        settings_obj = SeoSettings.get_solo()
        if not settings_obj.audit_on_article_publish:
            return
    except Exception:
        return
    target_url = f"/blog/{instance.slug}"
    transaction.on_commit(
        lambda: _schedule_trigger("article_published", "single_url", target_url, f"article:{instance.pk}")
    )
