from decimal import Decimal

from django.db import migrations
from django.db.models import Avg, Count


SAMPLE_REVIEWS = [
    ("عبدالله القحطاني", "أداء ممتاز وتصوير رائع"),
    ("سارة الدوسري", "تغليف آمن وتوصيل سريع"),
    ("محمد الشمري", "قيمة رائعة مقابل السعر"),
    ("نورة العتيبي", "مثالي للدراسة والملاحظات"),
    ("فهد الحربي", "تابلت عملي بسعر ممتاز"),
    ("ريم السبيعي", "أحبار تدوم طويلاً"),
    ("أمل الغامدي", "رواية مشوقة"),
    ("خالد الزهراني", "كتاب قيّم لا يُستغنى عنه"),
    ("يزيد المطيري", "مرجع شامل للتأسيس"),
]


def deactivate_sample_reviews(apps, schema_editor):
    ProductReview = apps.get_model("reviews", "ProductReview")
    Product = apps.get_model("catalog", "Product")

    for reviewer_name, title in SAMPLE_REVIEWS:
        ProductReview.objects.filter(
            reviewer_name=reviewer_name,
            title=title,
            is_verified_purchase=True,
        ).update(is_approved=False, is_verified_purchase=False)

    for product in Product.objects.only("pk").iterator():
        summary = ProductReview.objects.filter(
            product_id=product.pk,
            is_approved=True,
        ).aggregate(average=Avg("rating"), count=Count("id"))
        Product.objects.filter(pk=product.pk).update(
            rating_cache=summary["average"] or Decimal("0.00"),
            reviews_count_cache=summary["count"],
        )


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0008_deactivate_legacy_sales_campaigns"),
        ("reviews", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(deactivate_sample_reviews, migrations.RunPython.noop),
    ]
