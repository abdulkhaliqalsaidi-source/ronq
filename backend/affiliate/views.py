from datetime import date
import logging

from django.shortcuts import get_object_or_404
from django.db.models import Count, Prefetch
from django.db import IntegrityError, transaction
from django.http import HttpResponse, HttpResponseRedirect
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import AnonRateThrottle

from admin_api.permissions import HasModulePermission, IsAdminStaff
from admin_api.services import log_admin_action
from catalog.models import Product
from .models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer
from .selectors import get_click_analytics, get_public_product_offers, get_public_stores
from .serializers import (
    AdminAffiliateStoreSerializer,
    AdminClickLogSerializer,
    AdminProductOfferSerializer,
    AffiliateAnalyticsResponseSerializer,
    AffiliateQuickProductSerializer,
    FeedSourceSerializer,
    FeedSyncRunSerializer,
    ProductOfferSerializer,
    ProductOffersResponseSerializer,
    PublicAffiliateStoreSerializer,
)
from .services import (
    FeedImportError,
    build_feed_template,
    create_affiliate_product_with_offer,
    record_offer_click,
    safe_offer_destination,
    sync_feed_source,
)

logger = logging.getLogger(__name__)


class AffiliateRedirectThrottle(AnonRateThrottle):
    scope = "affiliate_redirect"


class ProductOffersView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={200: ProductOffersResponseSerializer}, tags=["Affiliate"])
    def get(self, request, product_slug: str):
        product = get_object_or_404(Product, slug=product_slug, is_active=True)
        offers = list(get_public_product_offers(product=product))
        return Response({
            "product": {"id": product.pk, "slug": product.slug, "name": product.name, "name_en": product.name_en},
            "offers": ProductOfferSerializer(offers, many=True, context={"request": request}).data,
            "currency": "SAR",
        })


class PublicAffiliateStoreListView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(responses={200: PublicAffiliateStoreSerializer(many=True)}, tags=["Affiliate"])
    def get(self, request):
        stores = get_public_stores()
        return Response(PublicAffiliateStoreSerializer(stores, many=True, context={"request": request}).data)


class AffiliateRedirectView(APIView):
    """Validate an active offer, record the click, and redirect to its stored URL."""
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AffiliateRedirectThrottle]

    @staticmethod
    def _response(response):
        response["X-Robots-Tag"] = "noindex, nofollow"
        response["Cache-Control"] = "no-store"
        response["Referrer-Policy"] = "no-referrer"
        return response

    @extend_schema(
        responses={
            302: OpenApiResponse(description="Redirect to the validated affiliate destination."),
            404: OpenApiResponse(description="Offer not found."),
            410: OpenApiResponse(description="Offer is inactive, stale, unavailable, or unsafe."),
            503: OpenApiResponse(description="Click could not be recorded."),
        },
        tags=["Affiliate"],
    )
    def get(self, request, offer_id: str):
        try:
            numeric_id = int(offer_id)
        except (TypeError, ValueError):
            return self._response(HttpResponse(status=status.HTTP_404_NOT_FOUND))
        offer = ProductOffer.objects.select_related("store", "product").filter(pk=numeric_id).first()
        if offer is None:
            return self._response(HttpResponse(status=status.HTTP_404_NOT_FOUND))
        if not offer.is_active or not offer.store.is_active:
            return self._response(HttpResponse(status=status.HTTP_410_GONE))
        destination = safe_offer_destination(offer)
        if not destination or offer.in_stock is False or offer.is_stale():
            return self._response(HttpResponse(status=status.HTTP_410_GONE))
        try:
            record_offer_click(offer=offer, request=request)
        except Exception:
            logger.exception("Could not record affiliate click for offer id %s", offer.pk)
            return self._response(HttpResponse(status=status.HTTP_503_SERVICE_UNAVAILABLE))
        return self._response(HttpResponseRedirect(destination))


class AffiliateAdminMixin:
    permission_classes = [IsAdminStaff, HasModulePermission]

    def get_permissions(self):
        self.required_perms = [self.permission_for_action()]
        return [permission() for permission in self.permission_classes]

    def permission_for_action(self):
        action = getattr(self, "action", "list")
        verb = "view"
        if action == "create":
            verb = "add"
        elif action in {"update", "partial_update", "toggle_active"}:
            verb = "change"
        elif action == "destroy":
            verb = "delete"
        return f"affiliate.{verb}_{self.permission_model}"

    def audit_action(self, instance, action):
        log_admin_action(
            user=self.request.user,
            action=f"{action}_{self.audit_resource_type}",
            resource_type=f"affiliate_{self.audit_resource_type}",
            resource_id=str(instance.pk),
        )

    def perform_create(self, serializer):
        try:
            with transaction.atomic():
                instance = serializer.save()
                self.audit_action(instance, "create")
        except IntegrityError as exc:
            raise ValidationError({"detail": "تعذر الحفظ بسبب سجل مطابق موجود بالفعل."}) from exc

    def perform_update(self, serializer):
        try:
            with transaction.atomic():
                instance = serializer.save()
                self.audit_action(instance, "update")
        except IntegrityError as exc:
            raise ValidationError({"detail": "تعذر الحفظ بسبب سجل مطابق موجود بالفعل."}) from exc


class AffiliateStoreAdminViewSet(AffiliateAdminMixin, viewsets.ModelViewSet):
    serializer_class = AdminAffiliateStoreSerializer
    permission_model = "affiliatestore"
    audit_resource_type = "store"
    queryset = AffiliateStore.objects.annotate(offer_count=Count("offers", distinct=True)).order_by("name")
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["network", "is_active"]
    search_fields = ["name", "merchant_key", "external_store_id"]
    ordering_fields = ["name", "network", "created_at"]

    def destroy(self, request, *args, **kwargs):
        store = self.get_object()
        store.is_active = False
        store.save(update_fields=["is_active", "updated_at"])
        self.audit_action(store, "deactivate")
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductOfferAdminViewSet(AffiliateAdminMixin, viewsets.ModelViewSet):
    serializer_class = AdminProductOfferSerializer
    permission_model = "productoffer"
    audit_resource_type = "offer"
    queryset = ProductOffer.objects.select_related("product", "store", "variant").order_by("-updated_at")
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["product", "store", "is_active", "in_stock"]
    search_fields = ["product__name", "product__slug", "store__name", "external_sku", "asin"]
    ordering_fields = ["price_sar", "updated_at", "last_synced_at"]

    def destroy(self, request, *args, **kwargs):
        offer = self.get_object()
        offer.is_active = False
        offer.save(update_fields=["is_active", "updated_at"])
        self.audit_action(offer, "deactivate")
        return Response(status=status.HTTP_204_NO_CONTENT)


class ClickLogAdminViewSet(AffiliateAdminMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AdminClickLogSerializer
    permission_model = "clicklog"
    queryset = ClickLog.objects.select_related("offer__product", "offer__store").order_by("-clicked_at")
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["offer", "offer__store", "offer__product"]
    ordering_fields = ["clicked_at"]


class AffiliateAnalyticsView(APIView):
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ["affiliate.view_affiliate_analytics"]

    @extend_schema(
        parameters=[
            OpenApiParameter("start_date", OpenApiTypes.DATE, description="Inclusive start date."),
            OpenApiParameter("end_date", OpenApiTypes.DATE, description="Inclusive end date."),
            OpenApiParameter("store", OpenApiTypes.INT, description="Filter by affiliate store ID."),
            OpenApiParameter("product", OpenApiTypes.INT, description="Filter by product ID."),
        ],
        responses={
            200: AffiliateAnalyticsResponseSerializer,
            400: OpenApiResponse(description="Invalid analytics filters."),
        },
        tags=["Affiliate Admin"],
    )
    def get(self, request):
        try:
            start_date = date.fromisoformat(request.query_params["start_date"]) if request.query_params.get("start_date") else None
            end_date = date.fromisoformat(request.query_params["end_date"]) if request.query_params.get("end_date") else None
            store_id = int(request.query_params["store"]) if request.query_params.get("store") else None
            product_id = int(request.query_params["product"]) if request.query_params.get("product") else None
        except (ValueError, TypeError):
            return Response({"detail": "معلمات التصفية غير صالحة."}, status=status.HTTP_400_BAD_REQUEST)
        if start_date and end_date and start_date > end_date:
            return Response({"detail": "تاريخ البداية يجب أن يسبق تاريخ النهاية."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(get_click_analytics(
            start_date=start_date, end_date=end_date, store_id=store_id, product_id=product_id,
        ))


class FeedSourceAdminViewSet(AffiliateAdminMixin, viewsets.ModelViewSet):
    serializer_class = FeedSourceSerializer
    permission_model = "productoffer"
    audit_resource_type = "feed_source"
    queryset = FeedSource.objects.select_related("store", "default_category").prefetch_related(
        Prefetch("runs", queryset=FeedSyncRun.objects.order_by("-started_at"))
    )
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["store", "format", "enabled"]
    search_fields = ["name", "store__name"]

    def get_permissions(self):
        self.required_perms = ["affiliate.manage_feeds"]
        return [permission() for permission in self.permission_classes]

    def destroy(self, request, *args, **kwargs):
        source = self.get_object()
        source.enabled = False
        source.save(update_fields=["enabled", "updated_at"])
        self.audit_action(source, "deactivate")
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], url_path="sync")
    def sync(self, request, pk=None):
        source = self.get_object()
        dry_run = request.data.get("dry_run", True)
        immediate = request.data.get("immediate", False)
        if not isinstance(dry_run, bool):
            return Response({"detail": "dry_run يجب أن يكون قيمة منطقية."}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(immediate, bool):
            return Response({"detail": "immediate يجب أن يكون قيمة منطقية."}, status=status.HTTP_400_BAD_REQUEST)
        if dry_run or immediate:
            try:
                result = sync_feed_source(source, dry_run=dry_run)
                self.audit_action(source, "preview" if dry_run else "sync")
                return Response(result)
            except FeedImportError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        from core.celery_utils import is_celery_broker_available

        if not is_celery_broker_available():
            return Response({"detail": "خدمة المهام الخلفية غير متاحة حالياً؛ استخدم الفحص أو المزامنة الفورية."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        try:
            from .tasks import sync_feed_source_task
            task = sync_feed_source_task.delay(source.pk)
            self.audit_action(source, "queue_sync")
            return Response({"task_id": task.id, "status": "queued"}, status=status.HTTP_202_ACCEPTED)
        except Exception:
            logger.exception("Could not queue affiliate feed import for source id %s", source.pk)
            return Response({"detail": "تعذر وضع المزامنة في قائمة التنفيذ حالياً."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class FeedSyncRunAdminViewSet(AffiliateAdminMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = FeedSyncRunSerializer
    permission_model = "productoffer"
    queryset = FeedSyncRun.objects.select_related("source").order_by("-started_at")
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["source", "status"]

    def get_permissions(self):
        self.required_perms = ["affiliate.manage_feeds"]
        return [permission() for permission in self.permission_classes]


class AffiliateQuickProductView(APIView):
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ["catalog.add_product", "affiliate.add_productoffer"]

    @extend_schema(
        request=AffiliateQuickProductSerializer,
        responses={201: OpenApiTypes.OBJECT, 400: OpenApiResponse(description="Invalid quick affiliate product payload.")},
        tags=["Affiliate Admin"],
    )
    def post(self, request):
        serializer = AffiliateQuickProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        created = create_affiliate_product_with_offer(data=serializer.validated_data)
        product = created["product"]
        offer = created["offer"]
        log_admin_action(
            user=request.user,
            action="quick_create_affiliate_product",
            resource_type="product",
            resource_id=product.pk,
            details={"offer_id": offer.pk, "store_id": offer.store_id, "price_sar": str(offer.price_sar)},
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        return Response(
            {
                "product_id": product.pk,
                "product_slug": product.slug,
                "product_name": product.name,
                "offer_id": offer.pk,
                "store_name": offer.store.name,
                "price_sar": str(offer.price_sar),
            },
            status=status.HTTP_201_CREATED,
        )


class FeedTemplateDownloadView(APIView):
    permission_classes = [IsAdminStaff, HasModulePermission]
    required_perms = ["affiliate.manage_feeds"]

    @extend_schema(
        parameters=[
            OpenApiParameter("template", OpenApiTypes.STR, description="Template format: csv, xml, or json."),
        ],
        responses={200: OpenApiTypes.BINARY, 400: OpenApiResponse(description="Unsupported template format.")},
        tags=["Affiliate Admin"],
    )
    def get(self, request):
        fmt = request.query_params.get("template", "csv")
        try:
            filename, content, content_type = build_feed_template(fmt)
        except FeedImportError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
