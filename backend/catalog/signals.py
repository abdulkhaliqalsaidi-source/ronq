"""
catalog.signals — Convert uploaded product images to WebP on save & cache invalidation.
"""
import io
import os
from pathlib import Path

from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.conf import settings
from django.core.cache import cache

try:
    from PIL import Image
except ImportError:
    Image = None  # Pillow not installed in test env — graceful degradation

from .models import ProductImage, Category

CACHE_KEY_CATEGORY_TREE = "jarir_category_tree"


def _process_image(image_field, max_width: int) -> None:
    """
    Re-encode an ImageField's file as WebP and save back to the same path.
    Raises ValueError if file is not a valid image.
    """
    if Image is None:
        return

    with Image.open(image_field.path) as img:
        img.verify()

    with Image.open(image_field.path) as img:
        img = img.convert("RGBA" if img.mode in ("RGBA", "LA") else "RGB")

        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.LANCZOS)

        original_path = Path(image_field.path)
        webp_path = original_path.with_suffix(".webp")

        save_kwargs = {"format": "WEBP", "quality": 82, "method": 4}
        if img.mode == "RGBA":
            save_kwargs["lossless"] = False

        img.save(str(webp_path), **save_kwargs)

    if webp_path != original_path:
        original_path.unlink(missing_ok=True)
        rel_path = os.path.relpath(str(webp_path), settings.MEDIA_ROOT)
        image_field.name = rel_path.replace("\\", "/")


@receiver(post_save, sender=ProductImage)
def convert_product_image_to_webp(sender, instance, created, **kwargs):
    """Convert to WebP after initial save (when the file is on disk)."""
    if not instance.image:
        return
    try:
        max_width = getattr(settings, "PRODUCT_IMAGE_MAX_WIDTH", 1200)
        _process_image(instance.image, max_width)
        ProductImage.objects.filter(pk=instance.pk).update(image=instance.image.name)
    except Exception:
        import logging
        logging.getLogger(__name__).exception(
            "Failed to convert product image pk=%s", instance.pk
        )


@receiver([post_save, post_delete], sender=Category)
def invalidate_category_tree_cache(sender, instance, **kwargs):
    """Purge cached category tree whenever categories change."""
    cache.delete(CACHE_KEY_CATEGORY_TREE)
