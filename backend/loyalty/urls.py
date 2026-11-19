from django.urls import path
from .views import JarirDiscountCardView

urlpatterns = [
    path("loyalty/card/", JarirDiscountCardView.as_view(), name="loyalty-card-detail"),
    path("loyalty/card/issue/", JarirDiscountCardView.as_view(), name="loyalty-card-issue"),
]
