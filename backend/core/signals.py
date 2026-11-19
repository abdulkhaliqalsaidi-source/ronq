from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from .models import StoreSettings

CACHE_KEY_STORE_SETTINGS = "jarir_store_settings"


@receiver([post_save, post_delete], sender=StoreSettings)
def invalidate_store_settings_cache(sender, instance, **kwargs):
    """Purge cached store settings whenever settings are modified."""
    cache.delete(CACHE_KEY_STORE_SETTINGS)
