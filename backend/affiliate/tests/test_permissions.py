from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient


class AffiliateAdminPermissionTests(TestCase):
    def test_staff_without_module_permission_is_denied(self):
        user = get_user_model().objects.create_user(username="staff", password="unused", is_staff=True)
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.get("/api/v1/admin/affiliate/stores/")
        self.assertEqual(response.status_code, 403)

    def test_superuser_can_view_affiliate_stores(self):
        user = get_user_model().objects.create_superuser(username="root", email="root@example.com", password="unused")
        client = APIClient()
        client.force_authenticate(user=user)
        response = client.get("/api/v1/admin/affiliate/stores/")
        self.assertEqual(response.status_code, 200)
