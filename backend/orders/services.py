"""
orders.services — Business logic for order creation.

Extracted from the view/serializer to keep logic testable in isolation.

create_order() is the ONLY entry point for creating an order.
It enforces all Spec §5 rules:
  - Server-side price computation
  - Atomic stock check + deduction
  - Price snapshot in OrderItem
  - Customer upsert
"""
from decimal import Decimal
from typing import Any
from django.db import transaction

from catalog.models import Product
from customers.models import Customer
from core.models import StoreSettings
from delivery.models import Zone
from payments.models import PaymentMethod
from .models import Order, OrderItem, OrderStatus


class InsufficientStockError(Exception):
    """Raised when a product has less stock than requested."""
    def __init__(self, product_name: str, available: int):
        self.product_name = product_name
        self.available = available
        super().__init__(
            f"الكمية المطلوبة من '{product_name}' غير متوفرة. "
            f"المتاح: {available}"
        )


def create_order(
    *,
    customer_name: str,
    phone: str,
    country_code: str,
    city: str,
    region: str,
    postal_code: str,
    zone_id: int,
    address_text: str,
    landmark: str,
    payment_method_id: int,
    items: list[dict],  # [{"product_id": int, "quantity": int}, ...]
    notes: str = "",
    coupon_code: str | None = None,
    fulfillment_type: str = "delivery",
    pickup_branch_id: int | None = None,
    location_lat: Decimal | None = None,
    location_lng: Decimal | None = None,
) -> Order:
    """
    Create an order atomically.

    Steps:
    1. Validate zone and payment method exist and are active.
    2. Lock products with select_for_update().
    3. Check stock and raise InsufficientStockError if needed.
    4. Deduct stock.
    5. Compute server-side totals (never trust client prices).
    6. Upsert customer.
    7. Create Order + OrderItems with price snapshots.
    """
    with transaction.atomic():
        from customers.models import normalize_international_phone
        phone = normalize_international_phone(phone, country_code)

        # --- Validate Store Settings ---
        store_settings = StoreSettings.get_solo()
        if not store_settings.enable_delivery:
            raise ValueError("خدمة التوصيل غير مفعّلة حالياً بالمتجر")

        # --- Validate zone ---
        try:
            zone = Zone.objects.get(pk=zone_id, is_active=True)
        except Zone.DoesNotExist:
            raise ValueError("منطقة التوصيل غير صالحة")
        if zone.country_code != country_code:
            raise ValueError("منطقة التوصيل لا تطابق دولة العنوان")
        if zone.delivery_fee is None:
            raise ValueError("لم تُحدد رسوم التوصيل لهذه الوجهة بعد")

        # --- Validate payment method ---
        try:
            payment_method = PaymentMethod.objects.get(pk=payment_method_id, is_active=True)
        except PaymentMethod.DoesNotExist:
            raise ValueError("طريقة الدفع غير صالحة")

        if payment_method.type == PaymentMethod.Type.WALLET and not store_settings.enable_wallet_payment:
            raise ValueError("الدفع عبر المحافظ الإلكترونية غير مفعّل حالياً بالمتجر")

        # --- Lock and fetch products in fixed order (by PK) to prevent deadlocks ---
        sorted_product_ids = sorted(list({item["product_id"] for item in items}))
        products_qs = (
            Product.objects
            .filter(pk__in=sorted_product_ids, is_active=True)
            .select_for_update()
            .order_by("pk")
        )
        products_map: dict[int, Product] = {p.pk: p for p in products_qs}

        # Validate all products exist
        for item in items:
            if item["product_id"] not in products_map:
                raise ValueError(f"المنتج بالمعرف {item['product_id']} غير موجود أو غير مفعّل")

        # Check stock quantities
        for item in items:
            product = products_map[item["product_id"]]
            if product.stock_quantity < item["quantity"]:
                raise InsufficientStockError(product.name, product.stock_quantity)

        # Deduct stock
        for item in items:
            product = products_map[item["product_id"]]
            product.stock_quantity -= item["quantity"]
            product.save(update_fields=["stock_quantity"])

        # --- Server-side price computation (Spec §5 rule 2) ---
        subtotal = Decimal("0.00")
        order_items_data = []
        for item in items:
            product = products_map[item["product_id"]]
            unit_price = product.price  # Snapshot at this moment
            quantity = item["quantity"]
            subtotal += unit_price * quantity
            order_items_data.append({
                "product": product,
                "product_name": product.name,
                "unit_price": unit_price,
                "quantity": quantity,
            })

        discount_amount = Decimal("0.00")
        applied_coupon_code = ""
        if coupon_code:
            from promotions.services import calculate_coupon_discount
            coupon_obj, discount_val = calculate_coupon_discount(coupon_code=coupon_code, subtotal=subtotal)
            discount_amount = discount_val
            applied_coupon_code = coupon_obj.code
            coupon_obj.usage_count += 1
            coupon_obj.save(update_fields=["usage_count"])

        taxable_net = max(Decimal("0.00"), subtotal - discount_amount)
        if country_code.upper() == "YE":
            # Yemen orders are exempt from Saudi ZATCA VAT (0% VAT applied)
            vat_amount = Decimal("0.00")
            order_currency = "YER"
        else:
            # ZATCA simplified 15% VAT calculation for VAT-inclusive retail prices
            vat_amount = round(taxable_net * Decimal("15.00") / Decimal("115.00"), 2)
            order_currency = (StoreSettings.get_solo().currency or "SAR").upper()

        import secrets
        pickup_branch = None
        pickup_pin = ""
        if fulfillment_type == Order.FulfillmentType.PICKUP:
            delivery_fee = Decimal("0.00")
            pickup_pin = f"{secrets.randbelow(1_000_000):06d}"
            if pickup_branch_id:
                from core.models import StoreBranch
                pickup_branch = StoreBranch.objects.filter(pk=pickup_branch_id, is_active=True).first()
        else:
            delivery_fee = zone.delivery_fee

        total = taxable_net + delivery_fee

        # --- Upsert customer (Spec §7) ---
        customer, _ = Customer.get_or_create_by_phone(phone=phone, name=customer_name)

        # --- Create order ---
        order = Order.objects.create(
            customer=customer,
            customer_name=customer_name,
            phone=phone,
            country_code=country_code,
            city=city,
            region=region,
            postal_code=postal_code,
            currency_code=order_currency,
            zone=zone,
            address_text=address_text,
            landmark=landmark,
            location_lat=location_lat,
            location_lng=location_lng,
            payment_method=payment_method,
            fulfillment_type=fulfillment_type,
            pickup_branch=pickup_branch,
            pickup_pin=pickup_pin,
            subtotal=subtotal,
            discount_amount=discount_amount,
            coupon_code=applied_coupon_code,
            vat_amount=vat_amount,
            delivery_fee=delivery_fee,
            total=total,
            status=OrderStatus.NEW,
            notes=notes,
        )

        # --- Soft stock reservation (15-min auto-release window) ---
        from datetime import timedelta
        from django.utils import timezone
        from .models import StockReservation
        res_expiry = timezone.now() + timedelta(minutes=15)
        for item in items:
            StockReservation.objects.create(
                order=order,
                product=products_map[item["product_id"]],
                quantity=item["quantity"],
                expires_at=res_expiry,
            )

        # --- Create order items with price snapshots ---
        OrderItem.objects.bulk_create([
            OrderItem(order=order, **item_data)
            for item_data in order_items_data
        ])

        # --- Log initial creation event in audit trail ---
        from .models import OrderStatusEvent
        OrderStatusEvent.objects.create(
            order=order,
            from_status="",
            to_status=OrderStatus.NEW,
            note="إنشاء الطلب كضيف",
        )

    return order


def change_status(
    order: Order,
    to_status: str,
    changed_by=None,
    note: str = "",
    rejection_reason: str = "",
) -> Order:
    """
    Mandatory central service for changing order status (Phase 2 Spec §3 Rule 1).
    Enforces atomic transaction, row lock, transition validation,
    stock returns (cancellation and rejection on delivery), timestamp updates,
    and append-only OrderStatusEvent logging.
    """
    from django.utils import timezone
    from .models import OrderStatusEvent, ALLOWED_TRANSITIONS, STOCK_RETURN_STATUSES, InvalidOrderTransition

    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(pk=order.pk)
        from_status = locked_order.status

        allowed = ALLOWED_TRANSITIONS.get(from_status, [])
        if to_status not in allowed:
            raise InvalidOrderTransition(
                f"لا يمكن نقل الطلب من '{locked_order.get_status_display()}' "
                f"إلى '{OrderStatus(to_status).label}'"
            )

        # Handle stock return for CANCELLED and REJECTED_ON_DELIVERY (Phase 2 Spec §3 Rule 6)
        if to_status in (OrderStatus.CANCELLED, OrderStatus.REJECTED_ON_DELIVERY):
            if from_status in STOCK_RETURN_STATUSES:
                locked_order._return_stock()

        update_fields = ["status"]
        locked_order.status = to_status

        if to_status == OrderStatus.DELIVERED:
            locked_order.delivered_at = timezone.now()
            update_fields.append("delivered_at")

        if to_status == OrderStatus.REJECTED_ON_DELIVERY:
            if not rejection_reason.strip():
                raise ValueError("سبب الرفض إلزامي عند رفض الطلب عند الاستلام")
            locked_order.rejection_reason = rejection_reason.strip()
            update_fields.append("rejection_reason")

        locked_order.save(update_fields=update_fields)

        # Append-only audit trail
        OrderStatusEvent.objects.create(
            order=locked_order,
            from_status=from_status,
            to_status=to_status,
            changed_by=changed_by,
            note=note,
        )

        order.status = locked_order.status
        order.delivered_at = locked_order.delivered_at
        order.rejection_reason = locked_order.rejection_reason

        try:
            from notifications.services import notify_order_milestone
            notify_order_milestone(locked_order, to_status)
        except Exception:
            pass

        return locked_order


@transaction.atomic
def confirm_order_pickup(
    *,
    order: Order,
    pickup_pin: str,
    changed_by=None,
) -> Order:
    """
    Validates pickup PIN for Click & Collect and transitions order to DELIVERED.
    """
    if order.fulfillment_type != Order.FulfillmentType.PICKUP:
        raise ValueError("هذا الطلب ليس طلب استلام من المعرض")

    if not order.pickup_pin or order.pickup_pin.strip() != pickup_pin.strip():
        raise ValueError("رمز الاستلام غير صحيح")

    from django.utils import timezone
    order.picked_up_at = timezone.now()
    order.save(update_fields=["picked_up_at"])

    # If new, confirm first then deliver
    if order.status == OrderStatus.NEW:
        order.transition_to(OrderStatus.CONFIRMED, changed_by=changed_by, note="تأكيد جاهزية المعرض للاستلام")
    if order.status == OrderStatus.CONFIRMED:
        # For pickup, direct deliver
        from .models import OrderStatusEvent
        order.status = OrderStatus.DELIVERED
        order.delivered_at = timezone.now()
        order.save(update_fields=["status", "delivered_at"])
        OrderStatusEvent.objects.create(
            order=order,
            from_status=OrderStatus.CONFIRMED,
            to_status=OrderStatus.DELIVERED,
            changed_by=changed_by,
            note=f"تم استلام العميل للطلب من الفرع بنجاح عبر رمز التحقق {pickup_pin}",
        )
    return order


@transaction.atomic
def record_order_item_serial(
    *,
    order_item_id: int,
    serial_number: str,
    scanned_by=None,
) -> Any:
    """Records an IMEI or device serial number for an order item."""
    from .models import OrderItem, OrderItemSerial
    item = OrderItem.objects.select_for_update().get(pk=order_item_id)
    return OrderItemSerial.objects.create(
        order_item=item,
        serial_number=serial_number.strip(),
        scanned_by=scanned_by,
    )

