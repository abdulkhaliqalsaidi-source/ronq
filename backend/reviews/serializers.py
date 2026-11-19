from rest_framework import serializers
from .models import ProductQuestion, ProductReview


class ProductReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReview
        fields = [
            "id", "reviewer_name", "rating", "title", "comment",
            "is_verified_purchase", "helpful_votes", "created_at",
        ]


class ProductReviewCreateSerializer(serializers.Serializer):
    reviewer_name = serializers.CharField(max_length=120)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(max_length=160, required=False, allow_blank=True)
    comment = serializers.CharField(min_length=5)


class ProductQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductQuestion
        fields = [
            "id", "author_name", "question", "answer", "answered_by", "created_at",
        ]


class ProductQuestionCreateSerializer(serializers.Serializer):
    author_name = serializers.CharField(max_length=120)
    question = serializers.CharField(min_length=5, max_length=255)
