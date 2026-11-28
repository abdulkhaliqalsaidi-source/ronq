from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.models import Product
from .models import ProductReview
from .selectors import (
    get_product_review_breakdown,
    list_product_questions,
    list_product_reviews,
)
from .serializers import (
    ProductQuestionCreateSerializer,
    ProductQuestionSerializer,
    ProductReviewCreateSerializer,
    ProductReviewSerializer,
)
from .services import (
    create_product_question,
    create_product_review,
    vote_review_helpful,
)


def get_client_ip(request) -> str:
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "127.0.0.1")


class ProductReviewsView(APIView):
    """
    GET /api/v1/products/{slug}/reviews/
    POST /api/v1/products/{slug}/reviews/
    """
    permission_classes = [AllowAny]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Reviews"])
    def get(self, request, slug):
        product = Product.objects.filter(slug=slug, is_active=True).first()
        if not product:
            raise NotFound("المنتج غير موجود")

        reviews = list_product_reviews(slug)
        serializer = ProductReviewSerializer(reviews, many=True)
        summary = get_product_review_breakdown(product.pk)

        return Response({
            "rating": product.rating_cache,
            "reviews_count": product.reviews_count_cache,
            "summary": summary,
            "results": serializer.data,
        }, status=status.HTTP_200_OK)

    @extend_schema(request=ProductReviewCreateSerializer, responses={201: ProductReviewSerializer}, tags=["Reviews"])
    def post(self, request, slug):
        product = Product.objects.filter(slug=slug, is_active=True).first()
        if not product:
            raise NotFound("المنتج غير موجود")

        serializer = ProductReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        customer = getattr(request.user, "customer_profile", None) if request.user.is_authenticated else None

        review = create_product_review(
            product=product,
            reviewer_name=data["reviewer_name"],
            rating=data["rating"],
            title=data.get("title", ""),
            comment=data["comment"],
            customer=customer,
        )

        return Response(ProductReviewSerializer(review).data, status=status.HTTP_201_CREATED)


class ReviewVoteHelpfulView(APIView):
    """
    POST /api/v1/reviews/{id}/helpful/
    """
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={200: OpenApiTypes.OBJECT}, tags=["Reviews"])
    def post(self, request, pk):
        review = ProductReview.objects.filter(pk=pk).first()
        if not review:
            raise NotFound("التقييم غير موجود")

        ip = get_client_ip(request)
        voted = vote_review_helpful(review_id=pk, ip_address=ip)
        if not voted:
            return Response({"detail": "لقد قمت بالتصويت لهذا التقييم مسبقاً"}, status=status.HTTP_400_BAD_REQUEST)

        review.refresh_from_db(fields=["helpful_votes"])
        return Response({"detail": "شكراً لتصويتك", "helpful_votes": review.helpful_votes}, status=status.HTTP_200_OK)


class ProductQuestionsView(APIView):
    """
    GET /api/v1/products/{slug}/questions/
    POST /api/v1/products/{slug}/questions/
    """
    permission_classes = [AllowAny]

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["Reviews"])
    def get(self, request, slug):
        product = Product.objects.filter(slug=slug, is_active=True).first()
        if not product:
            raise NotFound("المنتج غير موجود")

        questions = list_product_questions(slug)
        serializer = ProductQuestionSerializer(questions, many=True)
        return Response({"results": serializer.data}, status=status.HTTP_200_OK)

    @extend_schema(request=ProductQuestionCreateSerializer, responses={201: ProductQuestionSerializer}, tags=["Reviews"])
    def post(self, request, slug):
        product = Product.objects.filter(slug=slug, is_active=True).first()
        if not product:
            raise NotFound("المنتج غير موجود")

        serializer = ProductQuestionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        question = create_product_question(
            product=product,
            author_name=data["author_name"],
            question=data["question"],
        )
        return Response(ProductQuestionSerializer(question).data, status=status.HTTP_201_CREATED)
