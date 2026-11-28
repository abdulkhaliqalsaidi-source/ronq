import pytest
from rest_framework.test import APIClient
from b2b.models import B2BQuoteRequest, CorporateClient


@pytest.mark.django_db
class TestB2B:
    def setup_method(self):
        self.client = APIClient()

    def test_submit_and_retrieve_rfq(self):
        res = self.client.post("/api/v1/b2b/rfq/", {
            "company_name": "شركة التقنية المتقدمة المحدودة",
            "cr_number": "1010998877",
            "vat_number": "300123456700003",
            "contact_name": "م. طارق الزهراني",
            "email": "procurement@advtech.sa",
            "phone": "0502233445",
            "city": "الرياض",
            "project_title": "تأثيث وتجهيز معمل حواسيب لـ 50 محطة عمل",
            "requested_items": [
                {"name": "شاشات سامسونج 27 بوصة", "qty": 50},
                {"name": "لوحات مفاتيح وفأرة لاسلكية", "qty": 50},
            ],
        }, format="json")

        assert res.status_code == 201
        rfq_no = res.data["rfq_number"]
        assert rfq_no.startswith("RFQ-")
        assert res.data["status"] == "pending"

        # Unverified RFQ lookup blocked
        assert self.client.get(f"/api/v1/b2b/rfq/{rfq_no}/").status_code == 404

        detail_res = self.client.get(f"/api/v1/b2b/rfq/{rfq_no}/?cr_number=1010998877")
        assert detail_res.status_code == 200
        assert detail_res.data["company_name"] == "شركة التقنية المتقدمة المحدودة"
        assert len(detail_res.data["requested_items"]) == 2
