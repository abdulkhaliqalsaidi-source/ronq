import pytest
from decimal import Decimal
from rest_framework.test import APIClient
from catalog.models import Category, Product
from reviews.models import ProductReview, ProductQuestion


@pytest.mark.django_db
class TestReviewsEndpoints:
    def setup_method(self):
        from django.core.cache import cache
        cache.clear()
        self.client = APIClient()
        self.cat = Category.objects.create(name="إلكترونيات", slug="electronics")
        self.product = Product.objects.create(
            name="سماعات أبل إيربودز برو",
            slug="airpods-pro",
            category=self.cat,
            price=Decimal("999.00"),
            stock_quantity=10,
        )

    def test_submit_review_and_rating_cache_updated(self):
        # 1. Submit review 1 (5 stars)
        res1 = self.client.post(f"/api/v1/products/{self.product.slug}/reviews/", {
            "reviewer_name": "سعود الحربي",
            "rating": 5,
            "title": "عزل صوتي خرافي",
            "comment": "سماعة ممتازة جداً وعزل الضوضاء من أفضل ما جربت.",
        })
        assert res1.status_code == 201
        assert res1.data["rating"] == 5

        self.product.refresh_from_db()
        assert self.product.rating_cache == Decimal("5.00")
        assert self.product.reviews_count_cache == 1

        # 2. Submit review 2 (3 stars)
        res2 = self.client.post(f"/api/v1/products/{self.product.slug}/reviews/", {
            "reviewer_name": "أحمد الشهري",
            "rating": 3,
            "comment": "جيدة ولكن البطارية تنفد بسرعة مع العزل المكثف.",
        })
        assert res2.status_code == 201

        self.product.refresh_from_db()
        # Average: (5 + 3) / 2 = 4.00
        assert self.product.rating_cache == Decimal("4.00")
        assert self.product.reviews_count_cache == 2

    def test_list_reviews_with_breakdown(self):
        ProductReview.objects.create(
            product=self.product,
            reviewer_name="فيصل",
            rating=5,
            comment="ممتاز جداً",
            is_approved=True,
        )
        res = self.client.get(f"/api/v1/products/{self.product.slug}/reviews/")
        assert res.status_code == 200
        assert "summary" in res.data
        assert res.data["summary"]["total_reviews"] == 1
        assert len(res.data["results"]) == 1

    def test_vote_review_helpful(self):
        review = ProductReview.objects.create(
            product=self.product,
            reviewer_name="فيصل",
            rating=5,
            comment="ممتاز جداً",
            is_approved=True,
        )
        # First vote
        vote_res = self.client.post(f"/api/v1/reviews/{review.id}/helpful/")
        assert vote_res.status_code == 200
        assert vote_res.data["helpful_votes"] == 1

        # Duplicate vote from same IP should return 400
        vote_res2 = self.client.post(f"/api/v1/reviews/{review.id}/helpful/")
        assert vote_res2.status_code == 400

    def test_submit_and_list_product_question(self):
        q_res = self.client.post(f"/api/v1/products/{self.product.slug}/questions/", {
            "author_name": "عبدالله",
            "question": "هل تدعم السماعة الشحن اللاسلكي MagSafe؟",
        })
        assert q_res.status_code == 201

        list_res = self.client.get(f"/api/v1/products/{self.product.slug}/questions/")
        assert list_res.status_code == 200
        assert len(list_res.data["results"]) == 1
        assert list_res.data["results"][0]["question"] == "هل تدعم السماعة الشحن اللاسلكي MagSafe؟"
