from django.urls import path
from .views import RetrieveB2BRFQView, SubmitB2BRFQView

urlpatterns = [
    path("b2b/rfq/", SubmitB2BRFQView.as_view(), name="b2b-rfq-submit"),
    path("b2b/rfq/<str:rfq_number>/", RetrieveB2BRFQView.as_view(), name="b2b-rfq-detail"),
]
