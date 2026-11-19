from django.urls import path
from .views import CreateRepairTicketView, TrackRepairTicketView

urlpatterns = [
    path("repairs/tickets/", CreateRepairTicketView.as_view(), name="repairs-create-ticket"),
    path("repairs/track/", TrackRepairTicketView.as_view(), name="repairs-track-ticket"),
]
