"""
reviews.services

Business logic for product reviews, ratings, and questions.
Strictly follows django-architecture: services mutate state and perform atomic operations.
"""
from __future__ import annotations
from decimal import Decimal
from typing import Optional
from django.db import transaction
from django.db.models import Avg, Count
from catalog.models import Product
from customers.models import Customer
from orders.models import Order, OrderItem
from .models import ProductQuestion, ProductReview, ReviewHelpfulVote


def update_product_rating_cache(product_id: int) -> None:
    """Recalculate and update the cached rating and count on Product."""
    stats = (
        ProductReview.objects.filter(product_id=product_id, is_approved=True)
        .aggregate(avg_rating=Avg("rating"), total_count=Count("id"))
    )
    avg = stats["avg_rating"]
    total = stats["total_count"] or 0
    new_rating = Decimal(str(round(avg, 2))) if avg else Decimal("0.00")

    Product.objects.filter(pk=product_id).update(
        rating_cache=new_rating,
        reviews_count_cache=total,
    )


@transaction.atomic
def create_product_review(
    *,
    product: Product,
    reviewer_name: str,
    rating: int,
    comment: str,
    title: str = "",
    customer: Optional[Customer] = None,
) -> ProductReview:
    """
    Submits a review for a product, automatically detects verified purchase,
    and updates cached product ratings.
    """
    is_verified = False
    if customer:
        # Check if customer has a delivered order containing this product
        is_verified = OrderItem.objects.filter(
            order__customer=customer,
            order__status=Order.Status.DELIVERED,
            product=product,
        ).exists()

    review = ProductReview.objects.create(
        product=product,
        customer=customer,
        reviewer_name=reviewer_name,
        rating=rating,
        title=title,
        comment=comment,
        is_verified_purchase=is_verified,
        is_approved=True,  # Default approved for standard flow; can be changed via admin moderation
    )

    update_product_rating_cache(product.pk)
    return review


@transaction.atomic
def vote_review_helpful(*, review_id: int, ip_address: str) -> bool:
    """
    Increments helpful votes for a review if IP hasn't voted already.
    Returns True if vote was registered, False if already voted.
    """
    vote, created = ReviewHelpfulVote.objects.get_or_create(
        review_id=review_id,
        ip_address=ip_address,
    )
    if not created:
        return False

    ProductReview.objects.filter(pk=review_id).update(
        helpful_votes=ReviewHelpfulVote.objects.filter(review_id=review_id).count()
    )
    return True


@transaction.atomic
def create_product_question(
    *,
    product: Product,
    author_name: str,
    question: str,
) -> ProductQuestion:
    """Submits a customer question about a product."""
    return ProductQuestion.objects.create(
        product=product,
        author_name=author_name,
        question=question,
        is_published=True,
    )
