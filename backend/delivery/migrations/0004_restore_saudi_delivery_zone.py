from decimal import Decimal

from django.db import migrations


def restore_existing_saudi_destination(apps, schema_editor):
    Zone = apps.get_model('delivery', 'Zone')
    Zone.objects.filter(
        name='التوصيل داخل المملكة العربية السعودية',
        country_code='SA',
        delivery_fee__isnull=True,
    ).update(delivery_fee=Decimal('0.00'), is_active=True)


class Migration(migrations.Migration):
    dependencies = [
        ('delivery', '0003_zone_country_code_alter_zone_delivery_fee'),
    ]

    operations = [
        migrations.RunPython(restore_existing_saudi_destination, migrations.RunPython.noop),
    ]
