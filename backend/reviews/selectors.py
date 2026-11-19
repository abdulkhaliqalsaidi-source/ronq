"""
reviews.selectors

Read queries for reviews and customer Q&A.
Strictly follows django-architecture: selectors return querysets or dicts without mutating DB.
"""
from __future__ import annotations
from typing import Any, Dict
from django.db.models import Count, QuerySet
from .models import ProductQuestion, ProductReview


def list_product_reviews(product_slug: str) -> QuerySet[ProductReview]:
    """Returns approved reviews for a given product slug."""
    return (
        ProductReview.objects.filter(product__slug=product_slug, is_approved=True)
        .select_related("customer")
        .order_by("-helpful_votes", "-created_at")
    )


def list_product_questions(product_slug: str) -> QuerySet[ProductQuestion]:
    """Returns published questions for a given product slug."""
    return (
        ProductQuestion.objects.filter(product__slug=product_slug, is_published=True)
        .order_by("-created_at")
    )


def get_product_review_breakdown(product_id: int) -> Dict[str, Any]:
    """Returns a star-by-star rating breakdown (1 to 5 stars)."""
    counts = dict(
        ProductReview.objects.filter(product_id=product_id, is_approved=True)
        .values_list("rating")
        .annotate(total=Count("id"))
    )
    total_reviews = sum(counts.values())

    breakdown = {}
    for star in range(5, 0, -1):
        star_count = counts.get(star, 0)
        percentage = round((star_count / total_reviews * 100), 1) if total_reviews > 0 else 0.0
        breakdown[f"{star}_star"] = {
            "count": star_count,
            "percentage": percentage,
        }

    return {
        "total_reviews": total_reviews,
        "breakdown": breakdown,
    }
