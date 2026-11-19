from django.urls import path
from .views import RevealDigitalCodeView

urlpatterns = [
    path("digital-vault/reveal/", RevealDigitalCodeView.as_view(), name="digital-vault-reveal"),
]
