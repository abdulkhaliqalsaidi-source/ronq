"""Create staff groups for the affiliate-only storefront and legacy archives."""
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from affiliate.models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer
from b2b.models import B2BQuoteRequest, CorporateClient
from catalog.models import BookMetadata, Brand, Category, Collection, Product, ProductImage, ProductVariant
from core.models import FAQItem, HeroBanner, NewsletterSubscriber, PromoBanner, StaticPage, StoreSettings, TaxClass
from customers.models import Customer
from loyalty.models import JarirDiscountCard
from orders.models import Order, OrderItem, OrderStatusEvent
from payments.models import PaymentProof
from promotions.models import BankBinPromotion, Coupon, FreeGiftRule, GiftCard
from repairs.models import RepairTicket
from returns.models import CreditNote, ReturnItem, ReturnRequest
from reviews.models import ProductQuestion, ProductReview
from seo.models import (
    BlogArticle,
    CoreWebVitalsRecord,
    SearchConsoleMetric,
    SeoAlert,
    SeoNotification,
    SeoRecommendation,
    SeoScanRun,
    SeoSettings,
)
from trade_in.models import TradeInDeviceModel, TradeInQuote


def permissions_for(models, actions):
    permissions = []
    for model in models:
        content_type = ContentType.objects.get_for_model(model)
        codenames = [f"{action}_{model._meta.model_name}" for action in actions]
        permissions.extend(Permission.objects.filter(content_type=content_type, codename__in=codenames))
    return permissions


def set_group_permissions(name, permissions):
    group, _ = Group.objects.get_or_create(name=name)
    group.permissions.set(permissions)
    return group


class Command(BaseCommand):
    help = "تهيئة صلاحيات متجر العمولة وأرشيف السجلات السابقة"

    def handle(self, *args, **options):
        active_models = [
            StoreSettings, TaxClass, HeroBanner, PromoBanner, FAQItem, StaticPage,
            Category, Product, ProductImage, ProductVariant, Brand, Collection, BookMetadata,
            AffiliateStore, ProductOffer, FeedSource, FeedSyncRun, ClickLog,
            NewsletterSubscriber, ProductReview, ProductQuestion,
            SeoSettings, BlogArticle, SeoScanRun, SeoAlert, SeoNotification,
            SeoRecommendation, SearchConsoleMetric, CoreWebVitalsRecord,
        ]
        archive_models = [
            Order, OrderItem, OrderStatusEvent, PaymentProof, Customer,
            B2BQuoteRequest, CorporateClient, TradeInDeviceModel, TradeInQuote,
            RepairTicket, JarirDiscountCard, ReturnRequest, ReturnItem, CreditNote,
            BankBinPromotion, Coupon, FreeGiftRule, GiftCard,
        ]

        manager_permissions = permissions_for(active_models, ("view", "add", "change", "delete"))
        manager_permissions += permissions_for(archive_models, ("view",))
        manager_permissions += list(Permission.objects.filter(
            content_type=ContentType.objects.get_for_model(FeedSource),
            codename__in=("manage_feeds",),
        ))
        set_group_permissions("مدير المتجر", manager_permissions)

        affiliate_models = [AffiliateStore, ProductOffer, FeedSource, FeedSyncRun, ClickLog]
        affiliate_permissions = permissions_for(affiliate_models, ("view", "add", "change", "delete"))
        affiliate_permissions += list(Permission.objects.filter(
            content_type=ContentType.objects.get_for_model(FeedSource),
            codename="manage_feeds",
        ))
        affiliate_permissions += list(Permission.objects.filter(
            content_type=ContentType.objects.get_for_model(ProductOffer),
            codename="view_affiliate_analytics",
        ))
        set_group_permissions("مدير العروض بالعمولة", affiliate_permissions)

        catalog_models = [Category, Product, ProductImage, ProductVariant, Brand, Collection, BookMetadata]
        set_group_permissions(
            "مدير الكتالوج",
            permissions_for(catalog_models, ("view", "add", "change", "delete")),
        )

        content_models = [HeroBanner, PromoBanner, StaticPage, FAQItem, NewsletterSubscriber, ProductReview, ProductQuestion]
        set_group_permissions(
            "محرر المحتوى",
            permissions_for(content_models, ("view", "add", "change", "delete")),
        )

        set_group_permissions("مشاهد الأرشيف", permissions_for(archive_models, ("view",)))

        legacy_groups = [
            "موظف مبيعات",
            "مسؤول المستودع والتجهيز",
            "كاشير المعرض",
            "مندوب التوصيل",
            "دعم العملاء",
            "المحاسبة والمالية",
        ]
        for group in Group.objects.filter(name__in=legacy_groups):
            group.permissions.clear()

        self.stdout.write(self.style.SUCCESS("تم تجهيز أدوار العمولة وأرشيف الطلبات للقراءة فقط."))
