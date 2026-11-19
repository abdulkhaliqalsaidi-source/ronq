from django.contrib import admin
from .models import ProductQuestion, ProductReview, ReviewHelpfulVote


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "reviewer_name", "rating", "is_verified_purchase", "is_approved", "helpful_votes", "created_at")
    list_editable = ("is_approved",)
    list_filter = ("rating", "is_approved", "is_verified_purchase", "created_at")
    search_fields = ("reviewer_name", "title", "comment", "product__name")


@admin.register(ReviewHelpfulVote)
class ReviewHelpfulVoteAdmin(admin.ModelAdmin):
    list_display = ("review", "ip_address", "created_at")
    search_fields = ("ip_address", "review__product__name")


@admin.register(ProductQuestion)
class ProductQuestionAdmin(admin.ModelAdmin):
    list_display = ("product", "author_name", "question", "answered_by", "is_published", "created_at")
    list_editable = ("is_published",)
    list_filter = ("is_published", "created_at")
    search_fields = ("author_name", "question", "answer", "product__name")
