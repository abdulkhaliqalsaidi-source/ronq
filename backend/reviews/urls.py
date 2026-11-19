from django.urls import path
from .views import (
    ProductQuestionsView,
    ProductReviewsView,
    ReviewVoteHelpfulView,
)

urlpatterns = [
    path("products/<slug:slug>/reviews/", ProductReviewsView.as_view(), name="product-reviews"),
    path("products/<slug:slug>/questions/", ProductQuestionsView.as_view(), name="product-questions"),
    path("reviews/<int:pk>/helpful/", ReviewVoteHelpfulView.as_view(), name="review-vote-helpful"),
]
