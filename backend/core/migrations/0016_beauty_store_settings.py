"""Data migration to update StoreSettings to MIDAD Beauty branding."""
from django.db import migrations


def apply_beauty_store_settings(apps, schema_editor):
    StoreSettings = apps.get_model("core", "StoreSettings")
    obj, _ = StoreSettings.objects.get_or_create(pk=1)
    obj.store_name = "مِداد"
    obj.tagline = "وجهتك لاكتشاف الجمال"
    obj.primary_color = "#4A1942"
    obj.secondary_color = "#8B4A6B"
    obj.accent_color = "#C9A96E"
    obj.currency = "SAR"
    obj.save(
        update_fields=[
            "store_name",
            "tagline",
            "primary_color",
            "secondary_color",
            "accent_color",
            "currency",
        ]
    )


def revert_beauty_store_settings(apps, schema_editor):
    StoreSettings = apps.get_model("core", "StoreSettings")
    StoreSettings.objects.filter(pk=1).update(
        store_name="مِداد",
        tagline="منبع المعرفة والتقنية",
        primary_color="#0D2240",
        secondary_color="#0096C7",
        accent_color="#D4070E",
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0015_alter_storesettings_accent_color_and_more"),
    ]

    operations = [
        migrations.RunPython(apply_beauty_store_settings, revert_beauty_store_settings),
    ]
