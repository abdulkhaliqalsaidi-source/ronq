from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from core.models import FAQItem, HeroBanner, PromoBanner, StaticPage

from .permissions import HasModulePermission, IsAdminStaff
from .selectors import (
    get_admin_analytics_summary,
    get_admin_b2b_quotes,
    get_admin_brands,
    get_admin_categories,
    get_admin_coupons,
    get_admin_customers,
    get_admin_notification_logs,
    get_admin_notification_templates,
    get_admin_orders,
    get_admin_payment_methods,
    get_admin_payment_proofs,
    get_admin_product_images,
    get_admin_product_variants,
    get_admin_products,
    get_admin_profile,
    get_admin_repair_tickets,
    get_admin_reviews,
    get_admin_subscribers,
    get_admin_tradein_quotes,
    get_admin_zones,
    get_audit_logs,
    get_dashboard_overview_stats,
    get_store_settings,
)
from .serializers import (
    AdminAuditLogSerializer,
    AdminB2BQuoteSerializer,
    AdminBrandSerializer,
    AdminCategorySerializer,
    AdminCouponSerializer,
    AdminCustomerSerializer,
    AdminFAQItemSerializer,
    AdminHeroBannerSerializer,
    AdminLoginSerializer,
    AdminNewsletterSubscriberSerializer,
    AdminNotificationLogSerializer,
    AdminNotificationTemplateSerializer,
    AdminOrderSerializer,
    AdminPaymentMethodSerializer,
    AdminPaymentProofSerializer,
    AdminProductImageSerializer,
    AdminProductReviewSerializer,
    AdminProductSerializer,
    AdminProductVariantSerializer,
    AdminPromoBannerSerializer,
    AdminRepairTicketSerializer,
    AdminStaticPageSerializer,
    AdminStoreSettingsSerializer,
    AdminTradeInQuoteSerializer,
    AdminZoneSerializer,
)
from .services import (
    authenticate_admin_user,
    get_client_ip,
    log_admin_action,
    review_payment_proof,
    transition_admin_order,
    update_store_settings,
)


class AdminLoginView(APIView):
    """Authenticate staff/superuser and return JWT tokens + profile."""

    authentication_classes = []
    permission_classes = [AllowAny]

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

    def get(self, request: Request) -> Response:
        return Response(get_admin_profile(user=request.user), status=status.HTTP_200_OK)


class AdminOverviewView(APIView):
    """Return high-level KPIs for the dashboard home screen."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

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

    def get(self, request: Request) -> Response:
        settings_obj = get_store_settings()
        serializer = AdminStoreSettingsSerializer(settings_obj, context={"request": request})
        return Response(serializer.data, status=status.HTTP_200_OK)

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
    ordering_fields = ["created_at", "price", "stock_quantity", "name"]
    audit_resource_type = "product"

    def get_queryset(self):
        low_stock = self.request.query_params.get("low_stock") in ("1", "true", "True")
        return get_admin_products(low_stock_only=low_stock)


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


class AdminOrderViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminOrderSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["status", "payment_status", "fulfillment_type"]
    search_fields = ["number", "customer_name", "phone", "city"]

    def get_queryset(self):
        return get_admin_orders()

    @action(detail=True, methods=["post"])
    def transition(self, request: Request, pk=None) -> Response:
        order = self.get_object()
        new_status = str(request.data.get("status", "")).strip()
        note = str(request.data.get("note", "")).strip()
        rejection_reason = str(request.data.get("rejection_reason", "")).strip()
        updated = transition_admin_order(
            order=order,
            new_status=new_status,
            actor=request.user,
            note=note,
            rejection_reason=rejection_reason,
            ip_address=get_client_ip(request),
        )
        return Response(AdminOrderSerializer(updated).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["patch"], url_path="payment-status")
    def update_payment_status(self, request: Request, pk=None) -> Response:
        order = self.get_object()
        new_payment_status = str(request.data.get("payment_status", "")).strip()
        if new_payment_status not in ("unpaid", "paid", "refunded"):
            return Response({"detail": "حالة سداد غير صالحة."}, status=status.HTTP_400_BAD_REQUEST)
        order.payment_status = new_payment_status
        order.save(update_fields=["payment_status"])
        log_admin_action(
            user=request.user,
            action="update_order_payment_status",
            resource_type="order",
            resource_id=order.number or str(order.pk),
            details={"payment_status": new_payment_status},
            ip_address=get_client_ip(request),
        )
        return Response(AdminOrderSerializer(order).data, status=status.HTTP_200_OK)


class AdminZoneViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminZoneSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "country_code"]
    audit_resource_type = "delivery_zone"

    def get_queryset(self):
        return get_admin_zones()


class AdminPaymentMethodViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminPaymentMethodSerializer
    audit_resource_type = "payment_method"

    def get_queryset(self):
        return get_admin_payment_methods()


class AdminPaymentProofViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminPaymentProofSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["status"]

    def get_queryset(self):
        return get_admin_payment_proofs()

    @action(detail=True, methods=["post"])
    def review(self, request: Request, pk=None) -> Response:
        proof = self.get_object()
        decision = str(request.data.get("status", "")).strip()
        updated = review_payment_proof(
            proof=proof,
            decision=decision,
            actor=request.user,
            ip_address=get_client_ip(request),
        )
        return Response(
            AdminPaymentProofSerializer(updated, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class AdminCustomerViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]
    serializer_class = AdminCustomerSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "phone"]

    def get_queryset(self):
        return get_admin_customers()


class AdminCouponViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminCouponSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["code", "description"]
    audit_resource_type = "coupon"

    def get_queryset(self):
        return get_admin_coupons()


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


class AdminB2BQuoteViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminB2BQuoteSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["status"]
    search_fields = ["rfq_number", "project_title", "client__company_name"]
    audit_resource_type = "b2b_quote"

    def get_queryset(self):
        return get_admin_b2b_quotes()


class AdminTradeInQuoteViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminTradeInQuoteSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["status"]
    search_fields = ["customer_phone", "voucher_code", "device_model__name"]
    audit_resource_type = "tradein_quote"

    def get_queryset(self):
        return get_admin_tradein_quotes()


class AdminRepairTicketViewSet(AuditedAdminModelViewSet):
    serializer_class = AdminRepairTicketSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["status", "is_covered_under_warranty"]
    search_fields = ["ticket_number", "device_name", "serial_imei", "customer__name"]
    audit_resource_type = "repair_ticket"

    def get_queryset(self):
        return get_admin_repair_tickets()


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


class AdminAnalyticsSummaryView(APIView):
    """Return sales revenue, AOV, status breakdown, and top products."""

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminStaff]

    def get(self, request: Request) -> Response:
        return Response(get_admin_analytics_summary(), status=status.HTTP_200_OK)
