"""
digital_goods.services

Atomic code allocation, inventory sync, batch imports, and authorized decryption.
Strictly follows django-architecture: atomic transactions, row locks, no plaintext storage.
"""
from __future__ import annotations
from typing import Any, List
from django.db import transaction
from django.utils import timezone
from catalog.models import Product
from orders.models import Order
from .models import DigitalCode, encrypt_digital_code


@transaction.atomic
def import_batch_digital_codes(
    *,
    product: Product,
    plain_codes: List[str],
    batch_number: str = "",
) -> int:
    """
    Encrypts a batch of license keys/PINs and inserts them into the vault.
    Updates the product stock quantity.
    """
    objs = []
    for code in plain_codes:
        clean = code.strip()
        if not clean:
            continue
        objs.append(
            DigitalCode(
                product=product,
                encrypted_code=encrypt_digital_code(clean),
                batch_number=batch_number,
                is_assigned=False,
            )
        )

    DigitalCode.objects.bulk_create(objs)
    # Sync stock
    available = DigitalCode.objects.filter(product=product, is_assigned=False).count()
    Product.objects.filter(pk=product.pk).update(stock_quantity=available)
    return len(objs)


@transaction.atomic
def allocate_digital_codes_for_order(order: Order) -> list[DigitalCode]:
    """
    Atomically locks and allocates available encrypted digital codes to the order items.
    """
    allocated = []
    for item in order.items.select_related("product"):
        if item.product.item_type != Product.ItemType.DIGITAL:
            continue

        # Check if already assigned
        if hasattr(item, "digital_code") and item.digital_code is not None:
            allocated.append(item.digital_code)
            continue

        code_obj = (
            DigitalCode.objects.select_for_update()
            .filter(product=item.product, is_assigned=False)
            .first()
        )
        if not code_obj:
            raise RuntimeError(f"نفدت البطاقات الرقمية المتاحة للصنف: {item.product_name}")

        code_obj.assigned_order_item = item
        code_obj.is_assigned = True
        code_obj.assigned_at = timezone.now()
        code_obj.save(update_fields=["assigned_order_item", "is_assigned", "assigned_at"])
        allocated.append(code_obj)

    return allocated


@transaction.atomic
def reveal_digital_code_for_customer(
    *,
    order_number: str,
    item_id: int,
    customer_phone: str,
) -> dict[str, Any]:
    """
    Validates ownership via phone and order number, decrypts the code,
    and returns instructions.
    """
    from customers.models import saudi_phone_variants

    order = (
        Order.objects.select_for_update()
        .filter(number=order_number, phone__in=saudi_phone_variants(customer_phone))
        .first()
    )
    if not order:
        raise ValueError("الطلب غير موجود أو بيانات التحقق غير صحيحة")

    if order.payment_status != "paid":
        raise ValueError("الرموز الرقمية تصرف بعد تأكيد سداد قيمة الطلب")

    code_obj = (
        DigitalCode.objects.select_for_update()
        .filter(assigned_order_item_id=item_id, assigned_order_item__order=order)
        .first()
    )
    if not code_obj:
        # If order is paid but code wasn't allocated yet, allocate now
        allocated = allocate_digital_codes_for_order(order)
        code_obj = next((c for c in allocated if c.assigned_order_item_id == item_id), None)
        if not code_obj:
            raise ValueError("لم يُعثر على بطاقة رقمية مرتبطة بهذا البند")

    code_obj.revealed_at = timezone.now()
    code_obj.save(update_fields=["revealed_at"])

    plain_key = code_obj.get_plain_code()
    meta = getattr(code_obj.product, "digital_details", None)

    return {
        "order_number": order.number,
        "product_name": code_obj.product.name,
        "digital_code": plain_key,
        "platform": meta.platform if meta else "",
        "region": meta.region if meta else "",
        "instructions": meta.redemption_instructions if meta else "أدخل الرمز في حسابك بالمتجر لتفعيله.",
        "revealed_at": code_obj.revealed_at,
    }
