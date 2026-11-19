"""
orders.invoice_ye — Simplified Commercial Invoice for Yemen orders.

Exempt from Saudi ZATCA e-invoicing; generates standard international commercial invoice.
"""
import io
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from django.utils import timezone


def generate_yemen_invoice_pdf(order) -> bytes:
    """
    Generates a simplified commercial invoice PDF for shipments to Yemen (VAT 0%).
    """
    buf = io.BytesIO()
    p = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    jarir_red = colors.HexColor("#D4070E")
    jarir_navy = colors.HexColor("#1A2330")

    # Header banner
    p.setFillColor(jarir_red)
    p.rect(0, height - 85, width, 85, fill=1, stroke=0)

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 20)
    p.drawString(40, height - 42, "JARIR BOOKSTORE - COMMERCIAL INVOICE")
    p.setFont("Helvetica", 10)
    p.drawString(40, height - 62, "International Export Shipment to Yemen | 0% VAT (Non-ZATCA)")

    # Order details box
    p.setFillColor(jarir_navy)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(40, height - 115, f"Invoice / Order No: {order.number}")

    p.setFont("Helvetica", 10)
    created_str = order.created_at.strftime('%Y-%m-%d %H:%M:%S') if order.created_at else timezone.now().strftime('%Y-%m-%d %H:%M:%S')
    p.drawString(40, height - 135, f"Date: {created_str}")
    p.drawString(40, height - 150, f"Customer: {order.customer_name} | Phone: {order.phone}")
    destination = f"{order.address_text}, {order.city or 'Yemen'} (Country: {order.country_code})"
    p.drawString(40, height - 165, f"Delivery Destination: {destination[:70]}")
    p.drawString(40, height - 180, f"Payment Method: {order.payment_method.name if order.payment_method else 'COD / Bank Transfer'}")

    # Yemen Shipment Notice badge
    p.setFillColorRGB(0.96, 0.96, 0.98)
    p.rect(width - 220, height - 185, 180, 75, fill=1, stroke=0)
    p.setFillColor(jarir_navy)
    p.setFont("Helvetica-Bold", 9)
    p.drawString(width - 210, height - 130, "Destination: Republic of Yemen")
    p.setFont("Helvetica", 8)
    p.setFillColor(colors.HexColor("#4b5563"))
    p.drawString(width - 210, height - 145, "Carrier: DHL / Aramex International")
    p.drawString(width - 210, height - 160, "VAT Rate: 0.00% Exempt")
    p.drawString(width - 210, height - 175, "Customs duties payable at delivery")

    # Table Header
    y = height - 220
    p.setFillColorRGB(0.94, 0.94, 0.94)
    p.rect(40, y - 5, width - 80, 20, fill=1, stroke=0)
    p.setFillColor(jarir_navy)
    p.setFont("Helvetica-Bold", 9)
    p.drawString(50, y, "Item Description")
    p.drawString(330, y, "Qty")
    p.drawString(380, y, "Unit Price")
    currency = order.currency_code or "SAR"
    p.drawString(470, y, f"Total ({currency})")

    # Items
    p.setFont("Helvetica", 9)
    y -= 25
    for item in order.items.all():
        p.drawString(50, y, str(item.product_name)[:45])
        p.drawString(335, y, str(item.quantity))
        p.drawString(380, y, f"{item.unit_price:.2f}")
        p.drawString(470, y, f"{item.line_total:.2f}")
        y -= 20

    # Summary
    p.setStrokeColor(colors.HexColor("#e5e7eb"))
    p.line(40, y, width - 40, y)
    y -= 25

    p.setFillColor(jarir_navy)
    p.setFont("Helvetica", 10)
    p.drawString(330, y, "Subtotal:")
    p.drawString(470, y, f"{order.subtotal:.2f} {currency}")

    if order.discount_amount > 0:
        y -= 15
        p.drawString(330, y, f"Discount ({order.coupon_code or 'Promo'}):")
        p.drawString(470, y, f"-{order.discount_amount:.2f} {currency}")

    y -= 15
    p.drawString(330, y, "International Shipping:")
    p.drawString(470, y, f"{order.delivery_fee:.2f} {currency}")

    y -= 15
    p.drawString(330, y, "VAT (0% Export):")
    p.drawString(470, y, f"0.00 {currency}")

    y -= 22
    p.setFont("Helvetica-Bold", 12)
    p.drawString(330, y, "Total Payable:")
    p.drawString(470, y, f"{order.total:.2f} {currency}")

    # Customs & Legal Disclaimer Footer
    p.setFont("Helvetica-Bold", 8)
    p.setFillColor(jarir_red)
    p.drawString(40, 60, "Important Notice for Yemen Shipments:")
    p.setFont("Helvetica", 8)
    p.setFillColor(colors.HexColor("#4b5563"))
    p.drawString(40, 48, "Customs clearance fees and local import duties (if assessed by Yemeni customs) are the responsibility of the recipient.")
    p.drawString(40, 36, "Thank you for choosing Jarir Bookstore | Online Care: jarir.com | Riyadh, Kingdom of Saudi Arabia")

    p.showPage()
    p.save()
    return buf.getvalue()
