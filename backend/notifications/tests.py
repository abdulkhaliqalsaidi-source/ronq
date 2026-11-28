import pytest
from decimal import Decimal
from notifications.models import NotificationChannel, NotificationLog, NotificationStatus
from notifications.services import send_notification, notify_order_milestone
from orders.models import Order, OrderStatus
from customers.models import Customer
from delivery.models import Zone
from payments.models import PaymentMethod


@pytest.mark.django_db
class TestNotificationsService:
    def test_send_email_notification(self):
        log = send_notification(
            recipient="shopper@example.com",
            channel=NotificationChannel.EMAIL,
            subject="تأكيد استلام طلبك",
            content="مرحباً بك في متجر مِداد، تم استلام طلبك بنجاح.",
            metadata={"order_number": "JR-123456"},
        )
        assert log.pk is not None
        assert log.status == NotificationStatus.SENT
        assert log.recipient == "shopper@example.com"
        assert log.channel == NotificationChannel.EMAIL
        assert log.sent_at is not None

    def test_send_sms_notification(self):
        log = send_notification(
            recipient="+966501234567",
            channel=NotificationChannel.SMS,
            content="رمز التحقق الخاص بك هو 123456",
        )
        assert log.pk is not None
        assert log.status == NotificationStatus.SENT
        assert log.recipient == "+966501234567"
        assert log.channel == NotificationChannel.SMS

    def test_send_whatsapp_and_push_notification(self):
        wa_log = send_notification(
            recipient="+966555112233",
            channel=NotificationChannel.WHATSAPP,
            content="عزيزي العميل، طلبك في الطريق",
        )
        assert wa_log.status == NotificationStatus.SENT
        assert wa_log.channel == NotificationChannel.WHATSAPP

        push_log = send_notification(
            recipient="fcm-token-xyz-123",
            channel=NotificationChannel.PUSH,
            content="تخفيضات كبرى اليوم في متجر مِداد",
        )
        assert push_log.status == NotificationStatus.SENT
        assert push_log.channel == NotificationChannel.PUSH

    def test_order_milestone_notification_trigger(self):
        zone = Zone.objects.create(name="الرياض", country_code="SA", delivery_fee=Decimal("25.00"), is_active=True)
        pm = PaymentMethod.objects.create(name="بطاقة مدى", type=PaymentMethod.Type.MOYASAR, is_active=True)
        cust = Customer.objects.create(name="فهد القحطاني", phone="+966501112233")

        order = Order.objects.create(
            customer=cust,
            customer_name="فهد القحطاني",
            phone="+966501112233",
            city="الرياض",
            zone=zone,
            payment_method=pm,
            address_text="شارع الملك فهد",
            subtotal=Decimal("150.00"),
            delivery_fee=Decimal("0.00"),
            total=Decimal("150.00"),
            status=OrderStatus.CONFIRMED,
        )
        log = notify_order_milestone(order, "CONFIRMED")
        assert log is not None
        assert log.status == NotificationStatus.SENT
        assert order.number in log.content
        assert "تم تأكيد طلبك" in log.content

    def test_invalid_channel_fails_gracefully(self):
        log = send_notification(
            recipient="test@example.com",
            channel="unsupported_channel",
            content="محتوى تجريبي",
        )
        assert log.status == NotificationStatus.FAILED
        assert "غير مدعومة" in log.error_message

    def test_sms_and_whatsapp_fail_in_prod_when_unconfigured(self, settings):
        settings.DEBUG = False
        settings.ALLOW_MOCK_INTEGRATIONS = False
        settings.SMS_GATEWAY_URL = ""
        settings.OTP_SMS_API_URL = ""
        settings.WHATSAPP_API_TOKEN = ""
        settings.WHATSAPP_PHONE_NUMBER_ID = ""

        sms_log = send_notification(
            recipient="+966501234567",
            channel=NotificationChannel.SMS,
            content="اختبار إنتاج",
        )
        assert sms_log.status == NotificationStatus.FAILED

        wa_log = send_notification(
            recipient="+966501234567",
            channel=NotificationChannel.WHATSAPP,
            content="اختبار إنتاج",
        )
        assert wa_log.status == NotificationStatus.FAILED
