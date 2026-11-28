from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ProductReview(models.Model):
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="المنتج",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
        verbose_name="العميل",
    )
    reviewer_name = models.CharField("اسم المقيّم", max_length=120)
    rating = models.PositiveSmallIntegerField(
        "التقييم (1-5)",
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="تقييم من 1 إلى 5 نجوم",
    )
    title = models.CharField("عنوان التقييم", max_length=160, blank=True)
    comment = models.TextField("نص التقييم والملاحظات")
    is_verified_purchase = models.BooleanField("شراء مؤكد", default=False)
    is_approved = models.BooleanField("معتمد للعرض", default=True, db_index=True)
    helpful_votes = models.PositiveIntegerField("عدد المعجبين بالتقييم", default=0)
    created_at = models.DateTimeField("تاريخ التقييم", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "تقييم منتج"
        verbose_name_plural = "تقييمات المنتجات"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reviewer_name} ({self.rating}/5) — {self.product.name}"


class ReviewHelpfulVote(models.Model):
    review = models.ForeignKey(
        ProductReview,
        on_delete=models.CASCADE,
        related_name="helpful_votes_records",
        verbose_name="التقييم",
    )
    ip_address = models.GenericIPAddressField("عنوان IP")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "تصويت فائدة التقييم"
        verbose_name_plural = "تصويتات فائدة التقييمات"
        unique_together = ("review", "ip_address")

    def __str__(self):
        return f"Vote for Review #{self.review_id} from {self.ip_address}"


class ProductQuestion(models.Model):
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.CASCADE,
        related_name="questions",
        verbose_name="المنتج",
    )
    author_name = models.CharField("اسم السائل", max_length=120)
    question = models.CharField("السؤال", max_length=255)
    answer = models.TextField("إجابة فريق رَوْنَق", blank=True)
    answered_by = models.CharField("المجيب", max_length=120, blank=True, default="فريق خدمة عملاء رَوْنَق")
    is_published = models.BooleanField("منشور للعامة", default=True, db_index=True)
    created_at = models.DateTimeField("تاريخ السؤال", auto_now_add=True)

    class Meta:
        verbose_name = "سؤال حول المنتج"
        verbose_name_plural = "أسئلة المنتجات"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.author_name}: {self.question}"
