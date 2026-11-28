import pytest
from rest_framework.test import APIClient
from customers.models import Customer, PhoneLoginChallenge


@pytest.mark.django_db
class TestCustomerAuth:
    def setup_method(self):
        self.client = APIClient()

    def test_request_and_verify_phone_otp(self, settings):
        settings.DEBUG = True
        # 1. Request code
        req_res = self.client.post("/api/v1/auth/phone/request-code/", {"phone": "0501234567"})
        assert req_res.status_code == 200
        debug_code = req_res.data.get("debug_code")
        assert debug_code is not None

        # 2. Verify code
        verify_res = self.client.post("/api/v1/auth/phone/verify-code/", {
            "phone": "0501234567",
            "code": debug_code,
        })
        assert verify_res.status_code == 200
        assert "token" in verify_res.data
        assert "access" in verify_res.data
        assert "refresh" in verify_res.data
        assert verify_res.data["phone"] == "+966501234567"

        # 2b. Refresh JWT access token
        refresh_res = self.client.post("/api/v1/auth/token/refresh/", {
            "refresh": verify_res.data["refresh"],
        })
        assert refresh_res.status_code == 200
        assert "access" in refresh_res.data

        # 3. Authenticated profile check
        token = verify_res.data["token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me_res = self.client.get("/api/v1/auth/me/")
        assert me_res.status_code == 200
        assert me_res.data["phone"] == "+966501234567"

        # 4. Update profile
        patch_res = self.client.patch("/api/v1/auth/me/", {"name": "سارة عبدالله"})
        assert patch_res.status_code == 200
        assert patch_res.data["name"] == "سارة عبدالله"

        # 5. PDPL Data Export
        export_res = self.client.get("/api/v1/customer/data-export/")
        assert export_res.status_code == 200
        assert "compliance" in export_res.data
        assert export_res.data["customer_profile"]["name"] == "سارة عبدالله"

        # 6. PDPL Data Erasure
        erasure_res = self.client.post("/api/v1/customer/data-erasure/")
        assert erasure_res.status_code == 200
        assert "مسح" in erasure_res.data["detail"]

    def test_production_does_not_return_debug_code_when_sms_is_unconfigured(self, settings):
        settings.DEBUG = False
        settings.OTP_SMS_API_URL = ""
        settings.OTP_SMS_API_TOKEN = ""
        response = self.client.post("/api/v1/auth/phone/request-code/", {"phone": "0501234567"})
        assert response.status_code == 503
        assert "debug_code" not in response.data
        assert not PhoneLoginChallenge.objects.filter(phone="+966501234567").exists()

