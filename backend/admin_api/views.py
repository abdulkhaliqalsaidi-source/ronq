from django.db.models import Count, Min
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, status, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from affiliate.models import ProductOffer
from core.models import FAQItem, HeroBanner, PromoBanner, StaticPage

from .permissions import HasModulePermission, IsAdminStaff
from .selectors import (
    get_admin_brands,
    get_admin_categories,
    get_admin_customers,
    get_admin_notification_logs,
    get_admin_notification_templates,
    get_admin_product_images,
    get_admin_product_variants,
    get_admin_products,
    get_admin_profile,
    get_admin_reviews,
    get_admin_subscribers,
    get_audit_logs,
    get_dashboard_overview_stats,
    get_store_settings,
)
from .serializers import (
    AdminAuditLogSerializer,
    AdminBrandSerializer,
    AdminCategorySerializer,
    AdminCustomerSerializer,
    AdminFAQItemSerializer,
    AdminHeroBannerSerializer,
    AdminLoginSerializer,
    AdminNewsletterSubscriberSerializer,
    AdminNotificationLogSerializer,
    AdminNotificationTemplateSerializer,
    AdminProductImageSerializer,
    AdminProductReviewSerializer,
    AdminProductSerializer,
    AdminProductVariantSerializer,
    AdminPromoBannerSerializer,
    AdminStaticPageSerializer,
    AdminStoreSettingsSerializer,
)
from .services import (
    authenticate_admin_user,
    get_client_ip,
    log_admin_action,
    update_store_settings,
)


class AdminLoginThrottle(AnonRateThrottle):
    scope = "admin_login"


class AdminLoginView(APIView):
    """Authenticate staff/superuser and return JWT tokens + profile."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [AdminLoginThrottle]

    @extend_schema(request=AdminLoginSerializer, responses={200: OpenApiTypes.OBJECT}, tags=["Admin Auth"])
    def post(self, request: Request) -> Response:
        serializer = AdminLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = authenticate_admin_user(
            username=serializer.validated_data["username"],
            password=serializer.validated_data["password"],
            ip_address=get_client_ip(request),
        )
        return Response(result, status=status.HTTP_200_OK)


class AdminMeView(APIView):
    """Return current authenticated admin user profile and permissions."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Admin Auth"])
    def get(self, request: Request) -> Response:
        return Response(get_admin_profile(user=request.user), status=status.HTTP_200_OK)


class AdminOverviewView(APIView):
    """Return high-level KPIs for the dashboard home screen."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Admin Dashboard"])
    def get(self, request: Request) -> Response:
        return Response(get_dashboard_overview_stats(), status=status.HTTP_200_OK)


class AdminAuditLogListView(generics.ListAPIView):
    """Paginated list of admin audit logs."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminAuditLogSerializer

    def get_queryset(self):
        return get_audit_logs(
            action=self.request.query_params.get("action"),
            resource_type=self.request.query_params.get("resource_type"),
        )


class AdminStoreSettingsView(APIView):
    """Retrieve and update singleton StoreSettings."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff, HasModulePermission]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH"):
            self.required_perms = ("core.change_storesettings",)
        else:
            self.required_perms = ("core.view_storesettings",)
        return super().get_permissions()

    @extend_schema(responses={200: AdminStoreSettingsSerializer}, tags=["Admin Settings"])
    def get(self, request: Request) -> Response:
        settings_obj = get_store_settings()
        serializer = AdminStoreSettingsSerializer(settings_obj, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=AdminStoreSettingsSerializer,
        responses={200: AdminStoreSettingsSerializer},
        tags=["Admin Settings"],
    )
    def patch(self, request: Request) -> Response:
        settings_obj = get_store_settings()
        serializer = AdminStoreSettingsSerializer(
            settings_obj,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        updated = update_store_settings(
            validated_data=serializer.validated_data,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(
            AdminStoreSettingsSerializer(updated, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class AuditedAdminModelViewSet(viewsets.ModelViewSet):
    """Base ModelViewSet for admin CRUD endpoints with JWT auth and audit logging."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    audit_resource_type: str = "resource"

    def perform_create(self, serializer):
        instance = serializer.save()
        log_admin_action(
            user=self.request.user,
            action=f"create_{self.audit_resource_type}",
            resource_type=self.audit_resource_type,
            resource_id=str(instance.pk),
            ip_address=get_client_ip(self.request),
        )

    def perform_update(self, serializer):
        instance = serializer.save()
        log_admin_action(
            user=self.request.user,
            action=f"update_{self.audit_resource_type}",
            resource_type=self.audit_resource_type,
            resource_id=str(instance.pk),
            ip_address=get_client_ip(self.request),
        )

    def perform_destroy(self, instance):
        resource_id = str(instance.pk)
        instance.delete()
        log_admin_action(
            user=self.request.user,
            action=f"delete_{self.audit_resource_type}",
            resource_type=self.audit_resource_type,
            resource_id=resource_id,
            ip_address=get_client_ip(self.request),
        )


class AdminHeroBannerViewSet(AuditedAdminModelViewSet):
    queryset = HeroBanner.objects.all().order_by("sort_order", "-id")
    serializer_class = AdminHeroBannerSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    audit_resource_type = "hero_banner"


class AdminPromoBannerViewSet(AuditedAdminModelViewSet):
    queryset = PromoBanner.objects.all().order_by("sort_order", "-id")
    serializer_class = AdminPromoBannerSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    audit_resource_type = "promo_banner"


class AdminStaticPageViewSet(AuditedAdminModelViewSet):
    queryset = StaticPage.objects.all().order_by("title")
    serializer_class = AdminStaticPageSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["title", "title_en", "slug"]
    audit_resource_type = "static_page"


class AdminFAQItemViewSet(AuditedAdminModelViewSet):
    queryset = FAQItem.objects.all().order_by("category", "sort_order")
    serializer_class = AdminFAQItemSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["question", "question_en", "category"]
    audit_resource_type = "faq_item"


class AdminCategoryViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminCategorySerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "name_en", "slug"]
    audit_resource_type = "category"

    def get_queryset(self):
        return get_admin_categories()


class AdminBrandViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminBrandSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "name_en", "slug"]
    audit_resource_type = "brand"

    def get_queryset(self):
        return get_admin_brands()


class AdminProductViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminProductSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category", "brand", "is_active", "is_featured", "item_type"]
    search_fields = ["name", "name_en", "sku", "barcode", "slug"]
    ordering_fields = ["created_at", "name"]
    audit_resource_type = "product"

    def get_queryset(self):
        return get_admin_products()

    def _with_offer_context(self, objs):
        ids = [obj.pk for obj in objs] if isinstance(objs, list) else ([objs.pk] if getattr(objs, "pk", None) else [])
        ctx = super().get_serializer_context()
        summaries = {}
        if ids:
            rows = (
                ProductOffer.objects.filter(product_id__in=ids, is_active=True)
                .values("product_id")
                .annotate(offer_count=Count("id"), best_price_sar=Min("price_sar"))
            )
            summaries = {
                row["product_id"]: {
                    "offer_count": row["offer_count"],
                    "best_price_sar": row["best_price_sar"],
                }
                for row in rows
            }
        ctx["offer_summaries"] = summaries
        return ctx

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            items = list(page)
            serializer = self.get_serializer(items, many=True, context=self._with_offer_context(items))
            return self.get_paginated_response(serializer.data)
        items = list(queryset)
        serializer = self.get_serializer(items, many=True, context=self._with_offer_context(items))
        return Response(serializer.data)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, context=self._with_offer_context(instance))
        return Response(serializer.data)


class AdminProductImageViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminProductImageSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    audit_resource_type = "product_image"

    def get_queryset(self):
        return get_admin_product_images(product_id=self.request.query_params.get("product"))


class AdminProductVariantViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminProductVariantSerializer
    audit_resource_type = "product_variant"

    def get_queryset(self):
        return get_admin_product_variants(product_id=self.request.query_params.get("product"))


class AdminCustomerViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminCustomerSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "phone"]

    def get_queryset(self):
        return get_admin_customers()


class AdminReviewViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminProductReviewSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["is_approved", "rating"]
    search_fields = ["reviewer_name", "comment", "product__name"]
    audit_resource_type = "product_review"

    def get_queryset(self):
        return get_admin_reviews()


class AdminNewsletterSubscriberViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminNewsletterSubscriberSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["email"]
    audit_resource_type = "newsletter_subscriber"

    def get_queryset(self):
        return get_admin_subscribers()


class AdminNotificationTemplateViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminNotificationTemplateSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["code", "name"]
    audit_resource_type = "notification_template"

    def get_queryset(self):
        return get_admin_notification_templates()


class AdminNotificationLogViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminNotificationLogSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["channel", "status"]
    search_fields = ["recipient", "subject"]

    def get_queryset(self):
        return get_admin_notification_logs()
