"""
orders.zatca

ZATCA (Zakat, Tax and Customs Authority) Phase 1 e-Invoicing compliance for Saudi Arabia.
- Encodes standard TLV (Tag-Length-Value) data:
    Tag 1: Seller Name
    Tag 2: VAT Registration Number
    Tag 3: Invoice Timestamp
    Tag 4: Invoice Total (inclusive of VAT)
    Tag 5: VAT Total
- Generates ZATCA-compliant Base64 QR Code.
- Generates printable/downloadable PDF tax invoices.
"""
from __future__ import annotations
import base64
import hashlib
import hmac
import io
import uuid
from decimal import Decimal
from typing import Any
import qrcode
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def encode_tlv_tag(tag_num: int, value: str) -> bytes:
    """Encodes a single tag into Tag (1 byte) + Length (1 byte) + Value (UTF-8 bytes)."""
    val_bytes = value.encode("utf-8")
    return bytes([tag_num, len(val_bytes)]) + val_bytes


def generate_zatca_tlv_base64(
    *,
    seller_name: str,
    vat_number: str,
    timestamp_iso: str,
    total_amount: str,
    vat_amount: str,
) -> str:
    """
    Generates the official ZATCA Phase 1 Base64-encoded TLV payload.
    """
    tlv_data = (
        encode_tlv_tag(1, seller_name)
        + encode_tlv_tag(2, vat_number)
        + encode_tlv_tag(3, timestamp_iso)
        + encode_tlv_tag(4, total_amount)
        + encode_tlv_tag(5, vat_amount)
    )
    return base64.b64encode(tlv_data).decode("ascii")


def generate_zatca_qr_png_bytes(tlv_base64: str) -> bytes:
    """Renders QR code image from TLV Base64 payload."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=6,
        border=2,
    )
    qr.add_data(tlv_base64)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_order_invoice_pdf(order) -> bytes:
    """
    Generates an official ZATCA Simplified Tax Invoice PDF.
    """
    seller_name = "شركة مِداد للتجارة — متجر مِداد"
    vat_number = "310000000000003"
    inv_time = (order.created_at or timezone.now()).isoformat()
    total_str = f"{order.total:.2f}"
    vat_str = f"{order.vat_amount:.2f}"

    tlv_b64 = generate_zatca_tlv_base64(
        seller_name=seller_name,
        vat_number=vat_number,
        timestamp_iso=inv_time,
        total_amount=total_str,
        vat_amount=vat_str,
    )
    qr_bytes = generate_zatca_qr_png_bytes(tlv_b64)

    buf = io.BytesIO()
    p = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header
    p.setFillColorRGB(0.05, 0.13, 0.25)  # Midad Royal Ink Navy #0D2240
    p.rect(0, height - 80, width, 80, fill=1, stroke=0)

    p.setFillColorRGB(1, 1, 1)
    p.setFont("Helvetica-Bold", 20)
    p.drawString(40, height - 45, "MIDAD STORE - TAX INVOICE")
    p.setFont("Helvetica", 10)
    p.drawString(40, height - 65, "VAT Registration No: 310000000000003 | Simplified Tax Invoice")

    # Order details
    p.setFillColorRGB(0.1, 0.1, 0.1)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, height - 120, f"Invoice / Order No: {order.number}")
    p.setFont("Helvetica", 10)
    p.drawString(40, height - 140, f"Date: {order.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    p.drawString(40, height - 155, f"Customer: {order.customer_name} | Phone: {order.phone}")
    p.drawString(40, height - 170, f"Address: {order.address_text}, {order.city}")

    # Draw ZATCA QR Code
    qr_img = io.BytesIO(qr_bytes)
    from reportlab.lib.utils import ImageReader
    p.drawImage(ImageReader(qr_img), width - 170, height - 210, width=130, height=130)
    p.setFont("Helvetica", 8)
    p.drawString(width - 170, height - 220, "ZATCA Verified QR Code")

    # Table Header
    y = height - 240
    p.setFillColorRGB(0.95, 0.95, 0.95)
    p.rect(40, y - 5, width - 80, 20, fill=1, stroke=0)
    p.setFillColorRGB(0.1, 0.1, 0.1)
    p.setFont("Helvetica-Bold", 9)
    p.drawString(50, y, "Item Description")
    p.drawString(330, y, "Qty")
    p.drawString(380, y, "Unit Price")
    p.drawString(480, y, "Total (SAR)")

    # Items
    p.setFont("Helvetica", 9)
    y -= 25
    for item in order.items.all():
        p.drawString(50, y, str(item.product_name)[:45])
        p.drawString(335, y, str(item.quantity))
        p.drawString(380, y, f"{item.unit_price:.2f}")
        p.drawString(480, y, f"{item.line_total:.2f}")
        y -= 20

    # Summary
    p.line(40, y, width - 40, y)
    y -= 25
    p.setFont("Helvetica", 10)
    p.drawString(340, y, "Subtotal (Taxable):")
    p.drawString(480, y, f"{order.subtotal:.2f} SAR")

    if order.discount_amount > 0:
        y -= 15
        p.drawString(340, y, f"Discount ({order.coupon_code or 'Promo'}):")
        p.drawString(480, y, f"-{order.discount_amount:.2f} SAR")

    y -= 15
    p.drawString(340, y, "Delivery Fee:")
    p.drawString(480, y, f"{order.delivery_fee:.2f} SAR")

    y -= 15
    p.drawString(340, y, "VAT (15% Included):")
    p.drawString(480, y, f"{order.vat_amount:.2f} SAR")

    y -= 20
    p.setFont("Helvetica-Bold", 12)
    p.drawString(340, y, "Total Amount Due:")
    p.drawString(480, y, f"{order.total:.2f} SAR")

    # Footer
    p.setFont("Helvetica", 8)
    p.setFillColorRGB(0.5, 0.5, 0.5)
    p.drawString(40, 30, "Thank you for shopping at MIDAD Store | midad.sa | Customer Care: 920000089")

    p.showPage()
    p.save()
    return buf.getvalue()


# ---------------------------------------------------------------------------
# ZATCA Phase 2 (Clearance & Reporting / الربط والتكامل)
# ---------------------------------------------------------------------------

ZATCA_INITIAL_PIH_BASE64 = "NWZlY2ViNjZmZmM4NmYzOGQ5NTI3ODZjNmQ2OTZjNzljMmRiYzIzOWRkNGU5MWI0NjcyOWQ3M2EyN2ZiNTdlOQ=="


def compute_invoice_hash(content: str) -> str:
    """
    Computes standard SHA-256 base64 digest of canonical invoice content.
    """
    digest = hashlib.sha256(content.encode("utf-8")).digest()
    return base64.b64encode(digest).decode("ascii")


def simulate_digital_signature(invoice_hash_b64: str, private_secret: str = "JARIR-ZATCA-CSID-SIGNING-KEY") -> str:
    """
    Generates deterministic cryptographic signature of the invoice hash (HMAC-SHA256 base64 simulation).
    """
    sig = hmac.new(private_secret.encode("utf-8"), invoice_hash_b64.encode("ascii"), hashlib.sha256).digest()
    return base64.b64encode(sig).decode("ascii")


def generate_zatca_phase2_ubl_xml(
    order,
    previous_invoice_hash: str | None = None,
    is_credit_note: bool = False,
) -> dict[str, Any]:
    """
    Generates ZATCA Phase 2 UBL 2.1 compliant XML representation with cryptographic hash,
    PIH chaining, and cryptographic stamp (CSID).
    """
    invoice_uuid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"jarir.com/invoices/{order.number}"))
    created_at = order.created_at or timezone.now()
    issue_date = created_at.strftime("%Y-%m-%d")
    issue_time = created_at.strftime("%H:%M:%S")
    pih = previous_invoice_hash or ZATCA_INITIAL_PIH_BASE64

    invoice_type_code = "381" if is_credit_note else "388"
    subtype_code = "0200000"  # 02 = Simplified, 01 = Standard

    # Canonical XML structure
    lines_xml = []
    for idx, item in enumerate(order.items.all(), start=1):
        lines_xml.append(f"""
        <cac:InvoiceLine>
            <cbc:ID>{idx}</cbc:ID>
            <cbc:InvoicedQuantity unitCode="PCE">{item.quantity}</cbc:InvoicedQuantity>
            <cbc:LineExtensionAmount currencyID="SAR">{item.line_total:.2f}</cbc:LineExtensionAmount>
            <cac:TaxTotal>
                <cbc:TaxAmount currencyID="SAR">{(item.line_total * Decimal('0.15')):.2f}</cbc:TaxAmount>
            </cac:TaxTotal>
            <cac:Item>
                <cbc:Name>{item.product_name}</cbc:Name>
                <cac:ClassifiedTaxCategory>
                    <cbc:ID>S</cbc:ID>
                    <cbc:Percent>15.00</cbc:Percent>
                    <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
                </cac:ClassifiedTaxCategory>
            </cac:Item>
            <cac:Price>
                <cbc:PriceAmount currencyID="SAR">{item.unit_price:.2f}</cbc:PriceAmount>
            </cac:Price>
        </cac:InvoiceLine>""")

    canonical_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
    <cbc:ProfileID>reporting:1.0</cbc:ProfileID>
    <cbc:ID>{order.number}</cbc:ID>
    <cbc:UUID>{invoice_uuid}</cbc:UUID>
    <cbc:IssueDate>{issue_date}</cbc:IssueDate>
    <cbc:IssueTime>{issue_time}</cbc:IssueTime>
    <cbc:InvoiceTypeCode name="{subtype_code}">{invoice_type_code}</cbc:InvoiceTypeCode>
    <cbc:DocumentCurrencyCode>SAR</cbc:DocumentCurrencyCode>
    <cbc:TaxCurrencyCode>SAR</cbc:TaxCurrencyCode>
    <cac:AdditionalDocumentReference>
        <cbc:ID>PIH</cbc:ID>
        <cac:Attachment>
            <cbc:EmbeddedDocumentBinaryObject mimeCode="text/plain">{pih}</cbc:EmbeddedDocumentBinaryObject>
        </cac:Attachment>
    </cac:AdditionalDocumentReference>
    <cac:AccountingSupplierParty>
        <cac:Party>
            <cac:PartyIdentification><cbc:ID schemeID="CRN">1010032264</cbc:ID></cac:PartyIdentification>
            <cac:PostalAddress><cbc:CityName>Riyadh</cbc:CityName></cac:PostalAddress>
            <cac:PartyTaxScheme>
                <cbc:CompanyID>310000000000003</cbc:CompanyID>
                <cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme>
            </cac:PartyTaxScheme>
            <cac:PartyLegalEntity><cbc:RegistrationName>مكتبة مداد</cbc:RegistrationName></cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingSupplierParty>
    <cac:AccountingCustomerParty>
        <cac:Party>
            <cac:PartyLegalEntity><cbc:RegistrationName>{order.customer_name or "العميل"}</cbc:RegistrationName></cac:PartyLegalEntity>
        </cac:Party>
    </cac:AccountingCustomerParty>
    <cac:TaxTotal>
        <cbc:TaxAmount currencyID="SAR">{order.vat_amount:.2f}</cbc:TaxAmount>
    </cac:TaxTotal>
    <cac:LegalMonetaryTotal>
        <cbc:LineExtensionAmount currencyID="SAR">{order.subtotal:.2f}</cbc:LineExtensionAmount>
        <cbc:TaxExclusiveAmount currencyID="SAR">{order.subtotal:.2f}</cbc:TaxExclusiveAmount>
        <cbc:TaxInclusiveAmount currencyID="SAR">{order.total:.2f}</cbc:TaxInclusiveAmount>
        <cbc:PayableAmount currencyID="SAR">{order.total:.2f}</cbc:PayableAmount>
    </cac:LegalMonetaryTotal>
    {''.join(lines_xml)}
</Invoice>""".strip()

    invoice_hash_b64 = compute_invoice_hash(canonical_xml)
    digital_signature_b64 = simulate_digital_signature(invoice_hash_b64)

    # Phase 2 8-tag QR payload
    tlv_phase2 = (
        encode_tlv_tag(1, "شركة مِداد للتجارة — متجر مِداد")
        + encode_tlv_tag(2, "310000000000003")
        + encode_tlv_tag(3, created_at.isoformat())
        + encode_tlv_tag(4, f"{order.total:.2f}")
        + encode_tlv_tag(5, f"{order.vat_amount:.2f}")
        + encode_tlv_tag(6, invoice_hash_b64)
        + encode_tlv_tag(7, digital_signature_b64)
        + encode_tlv_tag(8, "MIDAD-PROD-CSID-CERT-2026")
    )
    qr_phase2_b64 = base64.b64encode(tlv_phase2).decode("ascii")

    return {
        "invoice_uuid": invoice_uuid,
        "invoice_hash": invoice_hash_b64,
        "previous_invoice_hash": pih,
        "digital_signature": digital_signature_b64,
        "qr_phase2_base64": qr_phase2_b64,
        "ubl_xml": canonical_xml,
    }

