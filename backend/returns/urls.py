from django.urls import path
from .views import ReturnRequestCreateView, ReturnRequestDetailView

urlpatterns = [
    path("returns/request/", ReturnRequestCreateView.as_view(), name="returns-request-create"),
    path("returns/<str:number>/", ReturnRequestDetailView.as_view(), name="returns-request-detail"),
]
