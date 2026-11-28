"""
catalog.models

Extended Jarir Bookstore enterprise schema:
- Hierarchical categories (multi-level tree)
- Brands and thematic Collections (e.g. Back to School, Weekly Deals)
- Product Variants (Color, Storage, Condition: New / Refurbished)
- Book-specific metadata (ISBN-13, Author, Publisher, Language, Pages, Sample PDF)
- Dynamic attributes (AttributeDefinition & ProductAttributeValue) for faceted search
- TaxClass linkage for ZATCA-compliant VAT calculations
"""
from django.db import models
from django.utils.text import slugify


class Brand(models.Model):
    name = models.CharField("الاسم بالعربية", max_length=120)
    name_en = models.CharField("الاسم بالإنجليزية", max_length=120, blank=True)
    slug = models.SlugField("المسار", max_length=140, unique=True, allow_unicode=True)
    logo = models.ImageField("الشعار", upload_to="catalog/brands/logos/", blank=True)
    banner = models.ImageField("بنر العلامة التجارية", upload_to="catalog/brands/banners/", blank=True)
    description = models.TextField("وصف العلامة التجارية", blank=True, default="")
    seo_title = models.CharField("عنوان SEO", max_length=200, blank=True, default="")
    seo_description = models.TextField("وصف SEO", blank=True, default="")
    canonical_url = models.URLField("الرابط الأساسي (Canonical)", max_length=500, blank=True, default="")
    robots_directive = models.CharField("توجيه الروبوتات", max_length=60, blank=True, default="index, follow")
    is_featured = models.BooleanField("مميزة في الرئيسية", default=False, db_index=True)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "علامة تجارية"
        verbose_name_plural = "العلامات التجارية"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)


class Category(models.Model):
    name = models.CharField("الاسم بالعربية", max_length=120)
    name_en = models.CharField("الاسم بالإنجليزية", max_length=120, blank=True)
    slug = models.SlugField("المسار", max_length=140, unique=True, allow_unicode=True)
    parent = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
        verbose_name="التصنيف الأب",
    )
    image = models.ImageField("الصورة", upload_to="catalog/categories/", blank=True)
    image_alt = models.CharField("النص البديل للصورة", max_length=255, blank=True, default="")
    icon = models.ImageField("الأيقونة", upload_to="catalog/categories/icons/", blank=True)
    icon_name = models.CharField(
        "اسم الأيقونة (MDI)",
        max_length=80,
        blank=True,
        help_text="مثال: mdi-book-open-page-variant-outline",
    )
    description = models.TextField("وصف التصنيف", blank=True, default="")
    seo_title = models.CharField("عنوان SEO", max_length=200, blank=True, default="")
    seo_description = models.TextField("وصف SEO", blank=True, default="")
    canonical_url = models.URLField("الرابط الأساسي (Canonical)", max_length=500, blank=True, default="")
    robots_directive = models.CharField("توجيه الروبوتات", max_length=60, blank=True, default="index, follow")
    focus_keyword = models.CharField("الكلمة المفتاحية المستهدفة", max_length=120, blank=True, default="")
    is_active = models.BooleanField("مفعّل", default=True, db_index=True)
    is_featured = models.BooleanField("يظهر في القائمة الرئيسية", default=False, db_index=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "تصنيف"
        verbose_name_plural = "التصنيفات"
        ordering = ["sort_order", "name"]

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)


class Product(models.Model):
    class ItemType(models.TextChoices):
        PHYSICAL = "physical", "منتج عادي"
        BOOK = "book", "كتاب مطبوع"
        DIGITAL = "digital", "بطاقة رقمية / برنامج"
        BUNDLE = "bundle", "حزمة مجمعة"

    name = models.CharField("الاسم بالعربية", max_length=220)
    name_en = models.CharField("الاسم بالإنجليزية", max_length=220, blank=True)
    slug = models.SlugField("المسار", max_length=240, unique=True, allow_unicode=True)
    sku = models.CharField("رمز المنتج (SKU)", max_length=64, blank=True, db_index=True)
    barcode = models.CharField("الباركود (Barcode/EAN)", max_length=64, blank=True, db_index=True)
    item_type = models.CharField("نوع المنتج", max_length=30, choices=ItemType.choices, default=ItemType.PHYSICAL, db_index=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="التصنيف",
    )
    brand = models.ForeignKey(
        Brand,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name="العلامة التجارية",
    )
    tax_class = models.ForeignKey(
        "core.TaxClass",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name="الفئة الضريبية",
    )
    price = models.DecimalField("السعر القديم", max_digits=12, decimal_places=2, default=0)
    compare_at_price = models.DecimalField(
        "السعر قبل الخصم",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="إذا أُدخل يُعرض كسعر مشطوب",
    )
    stock_quantity = models.PositiveIntegerField("الكمية المتاحة إجمالاً", default=0)
    is_active = models.BooleanField("مفعّل", default=True, db_index=True)
    is_featured = models.BooleanField("منتج مميز", default=False, db_index=True)
    is_best_seller = models.BooleanField("الأكثر مبيعاً", default=False, db_index=True)
    is_preorder = models.BooleanField("متاح للطلب المسبق (Pre-Order)", default=False, db_index=True)
    preorder_release_date = models.DateTimeField("تاريخ الإطلاق الرسمي للطلب المسبق", null=True, blank=True)
    preorder_deposit_amount = models.DecimalField("مبلغ العربون / الدفعة الأولى", max_digits=12, decimal_places=2, null=True, blank=True)
    rating_cache = models.DecimalField("متوسط التقييم", max_digits=3, decimal_places=2, default=0.00)
    reviews_count_cache = models.PositiveIntegerField("عدد التقييمات", default=0)
    warranty_info = models.CharField("معلومات الضمان", max_length=255, blank=True, default="ضمان الوكيل لمدة 24 شهراً")
    description = models.TextField("الوصف والمواصفات", blank=True)
    seo_title = models.CharField("عنوان SEO", max_length=200, blank=True, default="")
    seo_description = models.TextField("وصف SEO", blank=True, default="")
    canonical_url = models.URLField("الرابط الأساسي (Canonical)", max_length=500, blank=True, default="")
    robots_directive = models.CharField("توجيه الروبوتات", max_length=60, blank=True, default="index, follow")
    focus_keyword = models.CharField("الكلمة المفتاحية المستهدفة", max_length=120, blank=True, default="")
    primary_image_alt = models.CharField("النص البديل للصورة الرئيسية", max_length=255, blank=True, default="")
    affiliate_content = models.JSONField(
        "محتوى الأفلييت التحريري",
        default=dict,
        blank=True,
        help_text="بنية منظمة تشمل النظرة العامة، المميزات والعيوب، لمن يناسب المنتج، ونصائح الشراء.",
    )
    attributes = models.JSONField(
        "خصائص إضافية سريعة",
        default=dict,
        blank=True,
        help_text="مثال: {\"اللون\": \"رمادي فلكي\", \"سعة الذاكرة\": \"256 جيجابايت\"}",
    )
    created_at = models.DateTimeField("تاريخ الإضافة", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("آخر تحديث", auto_now=True, db_index=True)

    class Meta:
        verbose_name = "منتج"
        verbose_name_plural = "المنتجات"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    @property
    def is_in_stock(self) -> bool:
        return self.stock_quantity > 0

    @property
    def discount_percentage(self) -> int:
        if self.compare_at_price and self.compare_at_price > self.price:
            ratio = (self.compare_at_price - self.price) / self.compare_at_price
            return int(round(ratio * 100))
        return 0


class ProductVariant(models.Model):
    class Condition(models.TextChoices):
        NEW = "new", "جديد كلياً"
        REFURBISHED = "refurbished", "مجدد - درجة أولى"

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
        verbose_name="المنتج الأساسي",
    )
    title = models.CharField("اسم المتغير (مثال: أسود / 256 جيجابايت)", max_length=150)
    sku = models.CharField("رمز SKU الخاص بالمتغير", max_length=64, unique=True)
    barcode = models.CharField("الباركود", max_length=64, blank=True)
    price = models.DecimalField("السعر الخاص بالمتغير", max_digits=12, decimal_places=2, null=True, blank=True)
    compare_at_price = models.DecimalField("السعر قبل الخصم", max_digits=12, decimal_places=2, null=True, blank=True)
    stock_quantity = models.PositiveIntegerField("الكمية المتوفرة", default=0)
    condition = models.CharField("حالة المنتج", max_length=20, choices=Condition.choices, default=Condition.NEW)
    attributes = models.JSONField("سمات الخيار (مثال: لون، سعة)", default=dict, blank=True)
    is_active = models.BooleanField("متاح للطلب", default=True)

    class Meta:
        verbose_name = "متغير منتج (Variant)"
        verbose_name_plural = "متغيرات المنتجات"
        ordering = ["product", "title"]

    def __str__(self):
        return f"{self.product.name} — {self.title}"

    @property
    def effective_price(self):
        return self.price if self.price is not None else self.product.price

    @property
    def is_in_stock(self) -> bool:
        return self.stock_quantity > 0


class Collection(models.Model):
    name = models.CharField("اسم المجموعة", max_length=150)
    name_en = models.CharField("الاسم بالإنجليزية", max_length=150, blank=True)
    slug = models.SlugField("المسار", max_length=160, unique=True, allow_unicode=True)
    banner = models.ImageField("بنر المجموعة", upload_to="catalog/collections/", blank=True)
    is_active = models.BooleanField("نشطة", default=True, db_index=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)
    products = models.ManyToManyField(Product, blank=True, related_name="collections", verbose_name="المنتجات المشمولة")

    class Meta:
        verbose_name = "مجموعة ترويجية"
        verbose_name_plural = "المجموعات الترويجية"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)


class ProductImage(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="المنتج",
    )
    image = models.ImageField("الصورة", upload_to="catalog/products/")
    alt_text = models.CharField("النص البديل (Alt Text)", max_length=255, blank=True, default="")
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "صورة المنتج"
        verbose_name_plural = "صور المنتجات"
        ordering = ["sort_order"]

    def __str__(self):
        return f"صورة #{self.sort_order} — {self.product.name}"


class BookMetadata(models.Model):
    product = models.OneToOneField(
        Product,
        on_delete=models.CASCADE,
        related_name="book_details",
        verbose_name="المنتج (الكتاب)",
    )
    isbn = models.CharField("الرقم الدولي المعياري (ISBN-13)", max_length=32, blank=True, db_index=True)
    author = models.CharField("المؤلف", max_length=200, blank=True)
    publisher = models.CharField("دار النشر", max_length=200, blank=True)
    translator = models.CharField("المترجم", max_length=200, blank=True)
    pages_count = models.PositiveIntegerField("عدد الصفحات", null=True, blank=True)
    publish_year = models.PositiveSmallIntegerField("سنة النشر", null=True, blank=True)
    cover_type = models.CharField("نوع الغلاف (ورقي / مقوى)", max_length=60, blank=True)
    language = models.CharField("لغة الكتاب", max_length=60, default="العربية")
    sample_pdf = models.FileField("عينة تصفح (PDF)", upload_to="catalog/books/samples/", blank=True)

    class Meta:
        verbose_name = "بيانات الكتاب"
        verbose_name_plural = "بيانات الكتب"

    def __str__(self):
        return f"كتاب: {self.product.name} — {self.author or 'مؤلف غير محدد'}"


class AttributeDefinition(models.Model):
    name = models.CharField("اسم الخاصية بالعربية", max_length=100)
    name_en = models.CharField("الاسم بالإنجليزية", max_length=100, blank=True)
    code = models.CharField("الكود البرمجي (مثال: ram, storage)", max_length=50, unique=True)
    is_filterable = models.BooleanField("قابلة للفلترة الجانبية", default=True)
    sort_order = models.PositiveSmallIntegerField("الترتيب", default=0)

    class Meta:
        verbose_name = "تعريف خاصية (Attribute)"
        verbose_name_plural = "تعريفات الخصائص"
        ordering = ["sort_order", "name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class ProductAttributeValue(models.Model):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="attribute_values",
        verbose_name="المنتج",
    )
    attribute = models.ForeignKey(
        AttributeDefinition,
        on_delete=models.CASCADE,
        related_name="values",
        verbose_name="الخاصية",
    )
    value = models.CharField("القيمة (مثال: 512 جيجابايت)", max_length=200, db_index=True)

    class Meta:
        verbose_name = "قيمة خاصية المنتج"
        verbose_name_plural = "قيم خصائص المنتجات"
        unique_together = ("product", "attribute", "value")

    def __str__(self):
        return f"{self.product.name} | {self.attribute.name}: {self.value}"


class ProductBundle(models.Model):
    name = models.CharField("اسم الحزمة الترويجية", max_length=180)
    slug = models.SlugField("المسار", max_length=200, unique=True, allow_unicode=True)
    description = models.TextField("وصف ومزايا الحزمة", blank=True)
    bundle_price = models.DecimalField("سعر الحزمة النهائي", max_digits=12, decimal_places=2)
    original_price = models.DecimalField("السعر الأصلي الإجمالي للأصناف", max_digits=12, decimal_places=2)
    image = models.ImageField("صورة الحزمة", upload_to="catalog/bundles/", blank=True)
    is_active = models.BooleanField("مفعلة", default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "حزمة منتجات (Bundle)"
        verbose_name_plural = "حزم المنتجات التوفيرية"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    @property
    def savings_amount(self):
        if self.original_price and self.original_price > self.bundle_price:
            return self.original_price - self.bundle_price
        return 0


class BundleItem(models.Model):
    bundle = models.ForeignKey(
        ProductBundle,
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name="الحزمة",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="bundle_memberships",
        verbose_name="المنتج المشمول",
    )
    quantity = models.PositiveSmallIntegerField("الكمية المشمولة", default=1)

    class Meta:
        verbose_name = "عنصر حزمة"
        verbose_name_plural = "عناصر الحزم"
        unique_together = ("bundle", "product")

    def __str__(self):
        return f"{self.quantity}x {self.product.name} in {self.bundle.name}"


class WarrantyPlan(models.Model):
    name = models.CharField("اسم باقة الضمان (مثال: حماية مداد الشاملة)", max_length=150)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="warranty_plans",
        verbose_name="المنتج المحدد (اختياري)",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="warranty_plans",
        verbose_name="التصنيف المشمول (اختياري)",
    )
    duration_months = models.PositiveSmallIntegerField("مدة الضمان بالأشهر", default=24)
    price = models.DecimalField("سعر باقة الضمان", max_digits=10, decimal_places=2)
    coverage_details = models.TextField("تفاصيل التغطية (كسر الشاشة، السوائل، صيانة مجانية)")
    is_active = models.BooleanField("متاحة للاختيار", default=True)

    class Meta:
        verbose_name = "خطة ضمان ممتد"
        verbose_name_plural = "خطط الضمان الممتد (Jarir Care)"
        ordering = ["price"]

    def __str__(self):
        return f"{self.name} ({self.duration_months} شهر) — {self.price} ر.س"

