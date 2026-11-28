from django.urls import path

from .public_views import (
    PublicBlogArticleDetailView,
    PublicBlogArticleListView,
    PublicSeoMetaView,
)

urlpatterns = [
    path("seo/meta/", PublicSeoMetaView.as_view(), name="public-seo-meta"),
    path("blog/", PublicBlogArticleListView.as_view(), name="public-blog-list"),
    path("blog/<slug:slug>/", PublicBlogArticleDetailView.as_view(), name="public-blog-detail"),
]
