from django.conf import settings as django_settings
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.views import APIView

from .models import (
    FAQItem,
    HeroBanner,
    NewsletterSubscriber,
    PromoBanner,
    StaticPage,
    StoreSettings,
    TaxClass,
)
from .serializers import (
    FAQItemSerializer,
    HeroBannerSerializer,
    NewsletterSubscriptionSerializer,
    PromoBannerSerializer,
    StaticPageSerializer,
    StoreSettingsSerializer,
    TaxClassSerializer,
)


CACHE_KEY_STORE_SETTINGS = "jarir_store_settings"


class StoreSettingsView(APIView):
    """GET /api/v1/store-settings/ — public, no auth required, cached."""
    permission_classes = [AllowAny]

    @extend_schema(responses={200: StoreSettingsSerializer}, tags=["Core"])
    def get(self, request):
        from django.core.cache import cache
        cached = cache.get(CACHE_KEY_STORE_SETTINGS)
        if cached is not None:
            return Response(cached)
        settings = StoreSettings.get_solo()
        serializer = StoreSettingsSerializer(settings, context={"request": request})
        cache.set(CACHE_KEY_STORE_SETTINGS, serializer.data, 3600)
        return Response(serializer.data)


class NewsletterSubscriptionView(APIView):
    permission_classes = [AllowAny]
    throttle_scope = "newsletter"

    @extend_schema(
        request=NewsletterSubscriptionSerializer,
        responses={201: OpenApiTypes.OBJECT},
        tags=["Core"],
    )
    def post(self, request):
        serializer = NewsletterSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        subscriber = serializer.save()
        if serializer.send_welcome_email:
            send_mail(
                subject="مرحباً بك في نشرتنا البريدية",
                message="تم تسجيل بريدك لاستقبال أخبار المنتجات والعروض من المتجر.",
                from_email=getattr(django_settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[subscriber.email],
                fail_silently=True,
            )
        return Response(
            {"email": subscriber.email, "message": "تم تسجيل بريدك في النشرة البريدية."},
            status=status.HTTP_201_CREATED,
        )


class HeroBannerListView(generics.ListAPIView):
    """GET /api/v1/banners/hero/ — active hero banners within date range."""
    permission_classes = [AllowAny]
    serializer_class = HeroBannerSerializer

    def get_queryset(self):
        now = timezone.now()
        return (
            HeroBanner.objects.filter(is_active=True)
            .filter(
                (Q(starts_at__isnull=True) | Q(starts_at__lte=now))
                & (Q(ends_at__isnull=True) | Q(ends_at__gte=now))
            )
            .order_by("sort_order", "-id")
        )


class PromoBannerListView(generics.ListAPIView):
    """GET /api/v1/banners/promo/?position=home_middle"""
    permission_classes = [AllowAny]
    serializer_class = PromoBannerSerializer

    def get_queryset(self):
        qs = PromoBanner.objects.filter(is_active=True).order_by("sort_order", "-id")
        position = self.request.query_params.get("position")
        if position:
            qs = qs.filter(position=position)
        return qs


class StaticPageDetailView(generics.RetrieveAPIView):
    """GET /api/v1/pages/{slug}/"""
    permission_classes = [AllowAny]
    serializer_class = StaticPageSerializer
    lookup_field = "slug"
    queryset = StaticPage.objects.filter(is_published=True)


class FAQListView(generics.ListAPIView):
    """GET /api/v1/faqs/?category=orders"""
    permission_classes = [AllowAny]
    serializer_class = FAQItemSerializer

    def get_queryset(self):
        qs = FAQItem.objects.filter(is_active=True).order_by("category", "sort_order")
        cat = self.request.query_params.get("category")
        if cat:
            qs = qs.filter(category=cat)
        return qs


class TaxClassListView(generics.ListAPIView):
    """GET /api/v1/tax-classes/"""
    permission_classes = [AllowAny]
    serializer_class = TaxClassSerializer
    queryset = TaxClass.objects.all().order_by("-is_default", "name")


class HealthLiveView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Health"])
    def get(self, request):
        return Response({"status": "alive", "service": "jarir-backend"}, status=status.HTTP_200_OK)


class HealthReadyView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: OpenApiTypes.OBJECT, 503: OpenApiTypes.OBJECT}, tags=["Health"])
    def get(self, request):
        from django.db import connection
        checks = {"database": False}
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
            checks["database"] = True
        except Exception as exc:
            checks["database_error"] = str(exc)

        is_healthy = checks["database"]
        return Response(
            {"status": "ready" if is_healthy else "unhealthy", "checks": checks},
            status=status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class ApiV1RootView(APIView):
    """Public directory of available v1 storefront and admin API entrypoints."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Core"])
    def get(self, request):
        named_routes = [
            ("health-live", "health-live"),
            ("health-ready", "health-ready"),
            ("store-settings", "store-settings"),
            ("categories", "category-list"),
            ("categories-tree", "category-tree"),
            ("brands", "brand-list"),
            ("collections", "collection-list"),
            ("products", "product-list"),
            ("catalog-facets", "catalog-facets"),
            ("search-suggest", "search-suggest"),
            ("affiliate-stores", "affiliate-stores"),
            ("blog", "public-blog-list"),
            ("seo-meta", "public-seo-meta"),
            ("faqs", "faqs-list"),
            ("hero-banners", "hero-banners"),
            ("promo-banners", "promo-banners"),
            ("admin", "admin-api-root"),
            ("schema", "schema"),
            ("docs", "swagger-ui"),
        ]
        directory: dict[str, str] = {}
        for key, url_name in named_routes:
            try:
                directory[key] = reverse(url_name, request=request)
            except Exception:
                continue
        return Response(directory, status=status.HTTP_200_OK)


class ServiceRootView(APIView):
    """Lightweight service root view so `/` responds cleanly to browsers and platform probes."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Core"])
    def get(self, request):
        endpoints: dict[str, str] = {}
        for key, url_name in (
            ("health", "health-live"),
            ("ready", "health-ready"),
            ("api_v1", "api-v1-root"),
            ("docs", "swagger-ui"),
        ):
            try:
                endpoints[key] = reverse(url_name, request=request)
            except Exception:
                continue
        return Response(
            {
                "service": "rawnaq-backend",
                "status": "ok",
                "endpoints": endpoints,
            },
            status=status.HTTP_200_OK,
        )
