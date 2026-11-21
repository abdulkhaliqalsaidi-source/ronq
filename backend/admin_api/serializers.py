from rest_framework import serializers

from b2b.models import B2BQuoteRequest
from catalog.models import Brand, Category, Product, ProductImage, ProductVariant
from catalog.serializers import resolve_asset_or_media_url
from core.models import (
    AdminAuditLog,
    FAQItem,
    HeroBanner,
    NewsletterSubscriber,
    PromoBanner,
    StaticPage,
    StoreSettings,
)
from customers.models import Customer
from delivery.models import Zone
from notifications.models import NotificationLog, NotificationTemplate
from orders.models import Order, OrderItem, OrderStatusEvent
from payments.models import PaymentMethod, PaymentProof
from promotions.models import Coupon
from repairs.models import RepairTicket
from reviews.models import ProductReview
from trade_in.models import TradeInQuote


class AdminLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, required=True)
    password = serializers.CharField(write_only=True, required=True)


class AdminAuditLogSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True, default="System")

    class Meta:
        model = AdminAuditLog
        fields = [
            "id",
            "username",
            "action",
            "resource_type",
            "resource_id",
            "details",
            "ip_address",
            "created_at",
        ]
        read_only_fields = fields


class AdminStoreSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = [
            "store_name",
            "tagline",
            "logo",
            "favicon",
            "primary_color",
            "secondary_color",
            "accent_color",
            "whatsapp_number",
            "currency",
            "usd_rate",
            "return_policy",
            "operating_country",
            "tax_note",
            "footer_description",
            "enable_delivery",
            "enable_wallet_payment",
        ]


class AdminHeroBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = HeroBanner
        fields = [
            "id",
            "title",
            "subtitle",
            "image_desktop",
            "image_mobile",
            "link_url",
            "badge_text",
            "sort_order",
            "is_active",
            "starts_at",
            "ends_at",
        ]


class AdminPromoBannerSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoBanner
        fields = [
            "id",
            "title",
            "image",
            "link_url",
            "position",
            "sort_order",
            "is_active",
        ]


class AdminStaticPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaticPage
        fields = [
            "id",
            "title",
            "title_en",
            "slug",
            "content",
            "content_en",
            "meta_title",
            "meta_description",
            "is_published",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class AdminFAQItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FAQItem
        fields = [
            "id",
            "question",
            "question_en",
            "answer",
            "answer_en",
            "category",
            "sort_order",
            "is_active",
        ]


class AdminCategorySerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True, default=None)
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=140)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "parent",
            "parent_name",
            "image",
            "icon",
            "icon_name",
            "is_active",
            "is_featured",
            "sort_order",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        data["image"] = resolve_asset_or_media_url(instance.image, request)
        data["icon"] = resolve_asset_or_media_url(instance.icon, request)
        return data


class AdminBrandSerializer(serializers.ModelSerializer):
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=140)

    class Meta:
        model = Brand
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "logo",
            "banner",
            "is_featured",
            "is_active",
            "sort_order",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        data["logo"] = resolve_asset_or_media_url(instance.logo, request)
        data["banner"] = resolve_asset_or_media_url(instance.banner, request)
        return data


class AdminProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "product", "image", "sort_order"]


class AdminProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "product",
            "title",
            "sku",
            "barcode",
            "price",
            "compare_at_price",
            "stock_quantity",
            "condition",
            "is_active",
        ]


class AdminProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    brand_name = serializers.CharField(source="brand.name", read_only=True, default=None)
    slug = serializers.SlugField(required=False, allow_blank=True, max_length=240)
    images = AdminProductImageSerializer(many=True, read_only=True)
    variants = AdminProductVariantSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "name_en",
            "slug",
            "sku",
            "barcode",
            "item_type",
            "category",
            "category_name",
            "brand",
            "brand_name",
            "tax_class",
            "price",
            "compare_at_price",
            "stock_quantity",
            "is_active",
            "is_featured",
            "is_best_seller",
            "is_preorder",
            "warranty_info",
            "description",
            "attributes",
            "images",
            "variants",
            "created_at",
        ]
        read_only_fields = ["id", "images", "variants", "created_at"]


class AdminOrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ["id", "product", "product_name", "quantity", "unit_price", "line_total"]
        read_only_fields = fields


class AdminOrderStatusEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderStatusEvent
        fields = ["id", "from_status", "to_status", "note", "created_at"]
        read_only_fields = fields


class AdminOrderSerializer(serializers.ModelSerializer):
    zone_name = serializers.CharField(source="zone.name", read_only=True)
    payment_method_name = serializers.CharField(source="payment_method.name", read_only=True)
    items = AdminOrderItemSerializer(many=True, read_only=True)
    status_events = AdminOrderStatusEventSerializer(source="events", many=True, read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "number",
            "customer",
            "customer_name",
            "phone",
            "country_code",
            "city",
            "address_text",
            "zone",
            "zone_name",
            "payment_method",
            "payment_method_name",
            "fulfillment_type",
            "status",
            "payment_status",
            "subtotal",
            "delivery_fee",
            "discount_amount",
            "vat_amount",
            "total",
            "notes",
            "created_at",
            "items",
            "status_events",
        ]
        read_only_fields = fields


class AdminZoneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Zone
        fields = ["id", "name", "country_code", "delivery_fee", "is_active", "sort_order"]


class AdminPaymentMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentMethod
        fields = ["id", "name", "type", "account_number", "instructions", "is_active", "sort_order"]


class AdminPaymentProofSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.number", read_only=True)
    method_name = serializers.CharField(source="method.name", read_only=True)

    class Meta:
        model = PaymentProof
        fields = [
            "id",
            "order",
            "order_number",
            "method",
            "method_name",
            "reference_number",
            "receipt_image",
            "status",
            "created_at",
        ]
        read_only_fields = fields


class AdminCustomerSerializer(serializers.ModelSerializer):
    orders_count = serializers.IntegerField(read_only=True)
    total_spent = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = Customer
        fields = ["id", "name", "phone", "orders_count", "total_spent", "created_at"]
        read_only_fields = fields


class AdminCouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [
            "id",
            "code",
            "description",
            "discount_type",
            "discount_value",
            "min_order_amount",
            "max_discount",
            "usage_limit",
            "usage_count",
            "is_active",
            "valid_from",
            "valid_until",
            "created_at",
        ]
        read_only_fields = ["id", "usage_count", "created_at"]


class AdminProductReviewSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = ProductReview
        fields = [
            "id",
            "product",
            "product_name",
            "reviewer_name",
            "rating",
            "title",
            "comment",
            "is_verified_purchase",
            "is_approved",
            "created_at",
        ]
        read_only_fields = ["id", "product", "product_name", "reviewer_name", "rating", "title", "comment", "is_verified_purchase", "created_at"]


class AdminNewsletterSubscriberSerializer(serializers.ModelSerializer):
    class Meta:
        model = NewsletterSubscriber
        fields = ["id", "email", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class AdminB2BQuoteSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="client.company_name", read_only=True)

    class Meta:
        model = B2BQuoteRequest
        fields = [
            "id",
            "rfq_number",
            "client",
            "company_name",
            "project_title",
            "requested_items",
            "total_quoted_amount",
            "status",
            "admin_notes",
            "created_at",
        ]
        read_only_fields = ["id", "rfq_number", "client", "company_name", "requested_items", "created_at"]


class AdminTradeInQuoteSerializer(serializers.ModelSerializer):
    device_name = serializers.CharField(source="device_model.name", read_only=True)

    class Meta:
        model = TradeInQuote
        fields = [
            "id",
            "customer_phone",
            "device_model",
            "device_name",
            "screen_condition",
            "body_condition",
            "estimated_voucher_value",
            "status",
            "voucher_code",
            "created_at",
        ]
        read_only_fields = ["id", "customer_phone", "device_model", "device_name", "screen_condition", "body_condition", "created_at"]


class AdminRepairTicketSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = RepairTicket
        fields = [
            "id",
            "ticket_number",
            "customer",
            "customer_name",
            "device_name",
            "serial_imei",
            "fault_description",
            "status",
            "is_covered_under_warranty",
            "repair_cost",
            "technician_notes",
            "created_at",
        ]
        read_only_fields = ["id", "ticket_number", "customer", "customer_name", "device_name", "serial_imei", "fault_description", "created_at"]


class AdminNotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationTemplate
        fields = ["id", "code", "name", "channel", "subject_template", "body_template", "is_active", "updated_at"]
        read_only_fields = ["id", "updated_at"]


class AdminNotificationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationLog
        fields = ["id", "recipient", "channel", "subject", "status", "error_message", "created_at", "sent_at"]
        read_only_fields = fields

