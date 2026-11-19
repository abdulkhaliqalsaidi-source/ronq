import pytest
from rest_framework.test import APIClient
from core.models import StoreBranch
from repairs.models import RepairTicket


@pytest.mark.django_db
class TestRepairs:
    def setup_method(self):
        self.client = APIClient()
        self.branch = StoreBranch.objects.create(name="معرض مكة المكرمة", city="مكة المكرمة", address="طريق العزيزية")

    def test_create_and_track_repair_ticket(self):
        # 1. Create ticket
        res = self.client.post("/api/v1/repairs/tickets/", {
            "customer_name": "ماجد الغامدي",
            "customer_phone": "0503344556",
            "device_name": "لابتوب إتش بي بافيليون",
            "serial_imei": "HP5CD1234XYZ",
            "fault_description": "الجهاز لا يستجيب للشاحن ومروحة التبريد تصدر صوتاً مرتفعاً",
            "branch_id": self.branch.id,
            "is_covered_under_warranty": True,
        })
        assert res.status_code == 201
        ticket_no = res.data["ticket_number"]
        assert ticket_no.startswith("CARE-")

        # 2. Track ticket
        track_res = self.client.get(f"/api/v1/repairs/track/?ticket={ticket_no}&phone=0503344556")
        assert track_res.status_code == 200
        assert track_res.data["ticket_number"] == ticket_no
        assert track_res.data["branch_name"] == "معرض مكة المكرمة"
        assert track_res.data["status"] == "received"
