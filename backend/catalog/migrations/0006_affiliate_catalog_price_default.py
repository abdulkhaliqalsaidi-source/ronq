from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0005_category_icon_name")]

    operations = [
        migrations.AlterField(
            model_name="product",
            name="price",
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                max_digits=12,
                verbose_name="السعر القديم",
            ),
        ),
    ]
