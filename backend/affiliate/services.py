"""Validated affiliate operations. External feeds are uploaded by an authorized admin."""
from __future__ import annotations

import csv
import hashlib
import hmac
import ipaddress
import io
import json
import logging
import re
import socket
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from catalog.models import Brand, Category, Product, ProductVariant
from catalog.signals import CACHE_KEY_CATEGORY_TREE
from core.models import StoreSettings
from seo.signals import pause_auto_seo_audits
from .models import AffiliateStore, ClickLog, FeedSource, FeedSyncRun, ProductOffer

logger = logging.getLogger(__name__)
MAX_FEED_BYTES = 5 * 1024 * 1024
MAX_FEED_RECORDS = 50_000
NORMALIZED_FIELDS = {
    "product_id", "product_slug", "gtin", "variant_id", "price_sar", "currency",
    "affiliate_url", "external_offer_id", "external_sku", "asin", "in_stock",
    "original_price_sar", "coupon_code", "coupon_description",
    "name", "name_en", "description", "category", "brand", "image_url",
}
FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    "name": ("name", "title", "product_name", "الاسم", "اسم_المنتج"),
    "name_en": ("name_en", "title_en"),
    "description": ("description", "desc", "الوصف"),
    "category": ("category", "category_slug", "category_name", "categoryid", "category_id", "category_path", "product_type", "type", "التصنيف"),
    "brand": ("brand", "brand_slug", "brand_name", "vendor", "manufacturer", "العلامة", "الماركة"),
    "image_url": ("image_url", "image", "image_link", "picture", "pictures", "img", "photo", "main_image", "thumbnail", "الصورة"),
    "affiliate_url": ("affiliate_url", "url", "link", "product_url", "الرابط"),
    "price_sar": ("price_sar", "price", "sale_price", "current_price", "selling_price", "final_price", "offer_price", "discount_price", "price_amount", "السعر"),
    "original_price_sar": ("original_price_sar", "original_price", "oldprice", "old_price", "compare_at_price", "list_price", "regular_price", "retail_price", "price_before", "السعر_السابق"),
    "gtin": ("gtin", "barcode", "ean", "upc"),
    "currency": ("currency", "currencyid", "currency_id", "currency_code", "العملة"),
    "coupon_code": ("coupon_code", "coupon", "promo_code", "الكوبون"),
    "coupon_description": ("coupon_description", "coupon_desc"),
    "in_stock": ("in_stock", "availability", "available", "stock", "stock_status", "متوفر"),
    "external_offer_id": ("external_offer_id", "offer_id", "item_id", "id"),
    "external_sku": ("external_sku", "sku", "vendorcode", "vendor_code", "mpn"),
}

_PRICE_CURRENCY_MAP: dict[str, str] = {
    "SAR": "SAR",
    "ر.س.": "SAR",
    "ر.س": "SAR",
    "ريال": "SAR",
    "SR": "SAR",
    "US$": "USD",
    "USD": "USD",
    "$": "USD",
    "AED": "AED",
    "د.إ": "AED",
    "EUR": "EUR",
    "€": "EUR",
    "GBP": "GBP",
    "£": "GBP",
}

_XML_CONTAINER_TAGS = {
    "yml_catalog", "shop", "offers", "products", "items", "channel",
    "rss", "feed", "catalog", "categories", "currencies",
}


class FeedImportError(Exception):
    """A safe, user-visible feed validation or parsing failure."""


def safe_offer_destination(offer: ProductOffer) -> str | None:
    """Return the stored destination only when it meets the store allowlist."""
    try:
        parts = urlsplit((offer.affiliate_url or "").strip())
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            return None
        if parts.port not in (None, 443):
            return None
    except ValueError:
        return None
    hostname = parts.hostname.lower().rstrip(".")
    if hostname not in offer.store.trusted_hosts():
        return None
    return urlunsplit(("https", parts.netloc, parts.path or "/", parts.query, ""))


def _clean_referrer(value: str) -> str:
    try:
        parts = urlsplit(value.strip())
        if parts.scheme not in {"http", "https"} or not parts.hostname or parts.username or parts.password:
            return ""
        return urlunsplit((parts.scheme, parts.netloc, "", "", ""))[:512]
    except (TypeError, ValueError):
        return ""


def record_offer_click(*, offer: ProductOffer, request) -> ClickLog:
    """Persist a privacy-minimized click; raw IPs and forwarded headers are never stored."""
    ip_hash = ""
    hash_key = getattr(settings, "AFFILIATE_IP_HASH_KEY", "")
    remote_addr = request.META.get("REMOTE_ADDR", "")
    trusted_proxies = set(getattr(settings, "AFFILIATE_TRUSTED_PROXY_IPS", []))
    source_ip = remote_addr
    if remote_addr in trusted_proxies:
        forwarded_ip = request.META.get("HTTP_X_REAL_IP", "").strip()
        try:
            source_ip = str(ipaddress.ip_address(forwarded_ip))
        except ValueError:
            source_ip = ""
    if hash_key and source_ip:
        ip_hash = hmac.new(hash_key.encode(), source_ip.encode(), hashlib.sha256).hexdigest()
    return ClickLog.objects.create(
        offer=offer,
        referrer=_clean_referrer(request.META.get("HTTP_REFERER", "")),
        user_agent="".join(char for char in request.META.get("HTTP_USER_AGENT", "") if char.isprintable())[:256],
        ip_hash=ip_hash,
    )


def _parse_bool(value: str | None) -> bool | None:
    normalized = (value or "").strip().lower()
    if normalized in {"1", "true", "yes", "in stock", "available", "متوفر"}:
        return True
    if normalized in {"0", "false", "no", "out of stock", "unavailable", "نفد"}:
        return False
    return None


def _map_feed_row(row: dict, mapping: dict) -> dict:
    normalized = {}
    lower_row = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    for key in NORMALIZED_FIELDS:
        if key in mapping:
            source_field = mapping[key]
            val = row.get(source_field, "") if source_field else ""
            normalized[key] = str(val if val is not None else "").strip()
        else:
            val = ""
            for alias in FIELD_ALIASES.get(key, (key,)):
                candidate = row.get(alias)
                if candidate in (None, ""):
                    candidate = lower_row.get(alias.lower())
                if candidate not in (None, ""):
                    val = candidate
                    break
            normalized[key] = str(val).strip()
    return normalized


def _is_public_ip(ip_str: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return False
    return ip_obj.is_global


def validate_remote_feed_url(url: str, *, resolve_dns: bool = False) -> str:
    raw = (url or "").strip()
    try:
        parts = urlsplit(raw)
    except ValueError as exc:
        raise ValidationError("رابط التغذية غير صالح.") from exc
    if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
        raise ValidationError("يجب أن يستخدم رابط التغذية بروتوكول HTTPS الآمن فقط وبدون بيانات دخول.")
    if parts.port not in (None, 443):
        raise ValidationError("يُسمح فقط بالمنفذ القياسي 443 لروابط التغذية.")
    hostname = parts.hostname.lower().rstrip(".")
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith((".local", ".internal", ".localhost")):
        raise ValidationError("نطاق رابط التغذية غير مسموح به.")
    try:
        ip_literal = ipaddress.ip_address(hostname)
    except ValueError:
        ip_literal = None
    if ip_literal is not None and not _is_public_ip(str(ip_literal)):
        raise ValidationError("لا يُسمح باستيراد ملفات من عناوين شبكة محلية أو خاصة.")
    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise FeedImportError("تعذر حل اسم النطاق لرابط التغذية.") from exc
        ips = {item[4][0] for item in addr_info if item[4]}
        if not ips or any(not _is_public_ip(ip) for ip in ips):
            raise FeedImportError("النطاق يشير إلى عنوان شبكة داخلي أو غير مسموح به.")
    return urlunsplit(("https", parts.netloc, parts.path or "/", parts.query, ""))


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    max_repeats = 2
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validated = validate_remote_feed_url(newurl, resolve_dns=True)
        return super().redirect_request(req, fp, code, msg, headers, validated)


def _fetch_remote_feed(source_url: str) -> bytes:
    validated_url = validate_remote_feed_url(source_url, resolve_dns=True)
    opener = urllib.request.build_opener(_SafeRedirectHandler())
    req = urllib.request.Request(
        validated_url,
        headers={"User-Agent": "RawnaqBeautyFeedFetcher/1.0 (+https://rawnaq.sa)"},
    )
    try:
        with opener.open(req, timeout=15) as resp:
            raw = resp.read(MAX_FEED_BYTES + 1)
    except FeedImportError:
        raise
    except ValidationError as exc:
        raise FeedImportError(str(exc.message if hasattr(exc, "message") else exc)) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FeedImportError("تعذر جلب ملف التغذية من الرابط البعيد.") from exc
    if len(raw) > MAX_FEED_BYTES:
        raise FeedImportError("يتجاوز الملف البعيد الحد الأقصى المسموح (5 ميجابايت).")
    return raw


def _detect_csv_delimiter(text: str) -> str:
    """Detect delimiter (comma, semicolon, tab, or pipe) for partner CSV exports."""
    first_line = next((line for line in text.splitlines() if line.strip()), "")
    if not first_line:
        return ","
    counts = {sep: first_line.count(sep) for sep in (",", ";", "\t", "|")}
    best_sep, best_count = max(counts.items(), key=lambda item: item[1])
    if best_count > 0 and counts[","] == 0:
        return best_sep
    try:
        sample = "\n".join(text.splitlines()[:5])
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return best_sep if best_count > counts[","] else ","


def _extract_xml_rows(root: ET.Element, mapping: dict) -> list[dict]:
    """Extract normalized product rows from flat or YML/Admitad-style XML feeds."""
    rows: list[dict] = []

    def _walk(element: ET.Element) -> None:
        children = list(element)
        if not children:
            return
        local_tag = element.tag.split("}")[-1].lower()
        child_tags = [child.tag.split("}")[-1].lower() for child in children]
        is_container = (
            element is root
            or local_tag in _XML_CONTAINER_TAGS
            or (len(child_tags) >= 2 and len(set(child_tags)) == 1 and any(list(child) for child in children))
        )
        if is_container:
            for child in children:
                _walk(child)
            return

        row: dict[str, str] = {str(k): str(v) for k, v in element.attrib.items() if v is not None}
        for child in children:
            key = child.tag.split("}")[-1]
            subchildren = list(child)
            if subchildren:
                first_leaf = next(((sub.text or "").strip() for sub in child.iter() if (sub.text or "").strip()), "")
                if first_leaf and key not in row:
                    row[key] = first_leaf
            else:
                text_val = (child.text or "").strip()
                if text_val or key not in row:
                    row[key] = text_val
        if row:
            rows.append(_map_feed_row(row, mapping))
            if len(rows) > MAX_FEED_RECORDS:
                raise FeedImportError("تجاوز الملف الحد الأقصى لعدد السجلات.")

    _walk(root)
    return rows


def _extract_embedded_currency(raw: str) -> str:
    upper = (raw or "").upper()
    for token in sorted(_PRICE_CURRENCY_MAP, key=len, reverse=True):
        code = _PRICE_CURRENCY_MAP[token]
        if token.isascii() and token.isalpha():
            if re.search(rf"(?<![A-Z]){re.escape(token)}(?![A-Z])", upper):
                return code
        elif token in upper:
            return code
    return ""


def _parse_decimal_price(raw: str, *, allow_empty: bool = False) -> Decimal | None:
    text = (raw or "").strip()
    if not text or (allow_empty and text.lower() in {"-", "n/a", "na", "null", "none"}):
        if allow_empty:
            return None
        raise InvalidOperation("empty")
    cleaned = text
    for token in sorted(_PRICE_CURRENCY_MAP, key=len, reverse=True):
        cleaned = re.sub(re.escape(token), "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", cleaned)
    cleaned = cleaned.replace("\u00a0", "").replace(" ", "")
    if cleaned.count(",") == 1 and "." not in cleaned:
        cleaned = cleaned.replace(",", ".")
    return Decimal(cleaned)


def _read_feed(source: FeedSource) -> list[dict]:
    has_file = bool(source.file and getattr(source.file, "name", ""))
    has_url = bool((source.source_url or "").strip())
    if has_file:
        try:
            with source.file.open("rb") as feed_file:
                raw = feed_file.read(MAX_FEED_BYTES + 1)
        except OSError as exc:
            raise FeedImportError("تعذر قراءة ملف المصدر.") from exc
        if len(raw) > MAX_FEED_BYTES:
            raise FeedImportError("يتجاوز الملف الحد الأقصى المسموح (5 ميجابايت).")
    elif has_url:
        raw = _fetch_remote_feed(source.source_url)
    else:
        raise FeedImportError("لم يُرفق ملف أو رابط بالمصدر.")

    mapping = source.field_mapping or {}
    if not isinstance(mapping, dict) or set(mapping) - NORMALIZED_FIELDS:
        raise FeedImportError("خريطة الحقول تحتوي حقولاً غير معروفة.")
    rows = []
    if source.format == FeedSource.Format.CSV:
        try:
            text = raw.decode("utf-8-sig", errors="strict")
            delimiter = _detect_csv_delimiter(text)
            reader = csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter)
            if not reader.fieldnames:
                raise FeedImportError("ملف CSV لا يحتوي عناوين أعمدة.")
            for row in reader:
                rows.append(_map_feed_row(row, mapping))
                if len(rows) > MAX_FEED_RECORDS:
                    raise FeedImportError("تجاوز الملف الحد الأقصى لعدد السجلات.")
        except UnicodeDecodeError as exc:
            raise FeedImportError("يجب أن يكون ترميز CSV هو UTF-8.") from exc
        except csv.Error as exc:
            raise FeedImportError("تعذر تحليل ملف CSV.") from exc
    elif source.format == FeedSource.Format.XML:
        if re.search(br"<!\s*(DOCTYPE|ENTITY)", raw, flags=re.IGNORECASE):
            raise FeedImportError("ملفات XML التي تعرّف كيانات أو DTD غير مقبولة.")
        try:
            root = ET.fromstring(raw)
            rows = _extract_xml_rows(root, mapping)
        except ET.ParseError as exc:
            raise FeedImportError("ملف XML غير صالح.") from exc
    elif source.format == FeedSource.Format.JSON:
        try:
            payload = json.loads(raw.decode("utf-8-sig", errors="strict"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise FeedImportError("ملف JSON غير صالح أو ليس بترميز UTF-8.") from exc
        if isinstance(payload, dict):
            for key in ("products", "items", "offers", "data"):
                if isinstance(payload.get(key), list):
                    payload = payload[key]
                    break
        if not isinstance(payload, list):
            raise FeedImportError("يجب أن يكون ملف JSON مصفوفة منتجات أو يحتوي قائمة ضمن products/items/offers/data.")
        for item in payload:
            if not isinstance(item, dict):
                raise FeedImportError("كل عنصر في JSON يجب أن يكون كائناً.")
            rows.append(_map_feed_row(item, mapping))
            if len(rows) > MAX_FEED_RECORDS:
                raise FeedImportError("تجاوز الملف الحد الأقصى لعدد السجلات.")
    else:
        raise FeedImportError("صيغة الملف غير مدعومة.")
    return rows


def safe_image_url(value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        return ""
    if raw.startswith("/assets/"):
        if ".." in raw or "\\" in raw or any(ord(ch) < 32 for ch in raw):
            return ""
        return raw[:500]
    try:
        parts = urlsplit(raw)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            return ""
        if parts.port not in (None, 443):
            return ""
        hostname = parts.hostname.lower().rstrip(".")
        if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith((".local", ".internal")):
            return ""
        return urlunsplit(("https", parts.netloc, parts.path or "/", parts.query, ""))[:500]
    except ValueError:
        return ""


def _generate_unique_slug(model_cls, text: str, prefix: str) -> str:
    base = slugify(text or "", allow_unicode=False)[:180].strip("-")
    if not base:
        digest = hashlib.sha1((text or prefix).encode("utf-8")).hexdigest()[:10]
        base = f"{prefix}-{digest}"
    candidate = base
    counter = 2
    while model_cls.objects.filter(slug=candidate).exists():
        suffix = f"-{counter}"
        candidate = f"{base[: 190 - len(suffix)]}{suffix}"
        counter += 1
    return candidate


def _resolve_or_create_category(source: FeedSource, raw_category: str) -> tuple[Category, bool]:
    cat_label = (raw_category or "").strip()
    if cat_label:
        cat_slug = slugify(cat_label, allow_unicode=False)
        existing = Category.objects.filter(
            Q(slug__iexact=cat_label)
            | (Q(slug=cat_slug) if cat_slug else Q(pk__isnull=True))
            | Q(name__iexact=cat_label)
            | Q(name_en__iexact=cat_label)
        ).first()
        if existing:
            if not existing.is_active:
                existing.is_active = True
                existing.save(update_fields=["is_active"])
            return existing, False
        created_cat = Category.objects.create(
            name=cat_label[:100],
            name_en=cat_label[:100],
            slug=_generate_unique_slug(Category, cat_label, "cat"),
            is_active=True,
        )
        return created_cat, True
    if source.default_category_id and source.default_category:
        return source.default_category, False
    fallback, created = Category.objects.get_or_create(
        slug="partner-beauty",
        defaults={
            "name": "منتجات الشركاء",
            "name_en": "Partner Products",
            "is_active": True,
        },
    )
    return fallback, created


def _resolve_or_create_brand(raw_brand: str) -> Brand | None:
    brand_label = (raw_brand or "").strip()
    if not brand_label:
        return None
    brand_slug = slugify(brand_label, allow_unicode=False)
    existing = Brand.objects.filter(
        Q(slug__iexact=brand_label)
        | (Q(slug=brand_slug) if brand_slug else Q(pk__isnull=True))
        | Q(name__iexact=brand_label)
        | Q(name_en__iexact=brand_label)
    ).first()
    if existing:
        return existing
    return Brand.objects.create(
        name=brand_label[:100],
        name_en=brand_label[:100],
        slug=_generate_unique_slug(Brand, brand_label, "brand"),
        is_active=True,
    )


def _find_product(row: dict, *, allow_inactive: bool = False) -> Product | None:
    base_qs = Product.objects.all() if allow_inactive else Product.objects.filter(is_active=True)
    if row.get("product_id"):
        try:
            pk_val = int(row["product_id"])
        except (TypeError, ValueError) as exc:
            raise FeedImportError("معرف product_id غير صالح.") from exc
        product = base_qs.filter(pk=pk_val).first()
        if product is None:
            raise FeedImportError("لم يُعثر على منتج مطابق بمعرف صريح.")
        return product
    if row.get("product_slug"):
        product = base_qs.filter(slug=row["product_slug"]).first()
        if product is None and not allow_inactive:
            raise FeedImportError("لم يُعثر على منتج مطابق بمعرف صريح.")
        return product
    if row.get("gtin"):
        product = base_qs.filter(barcode=row["gtin"]).first()
        if product is None and not allow_inactive:
            raise FeedImportError("لم يُعثر على منتج مطابق بمعرف صريح.")
        return product
    if not allow_inactive:
        raise FeedImportError("يلزم تطابق صريح عبر product_id أو product_slug أو GTIN.")
    return None


def _find_or_create_product(
    source: FeedSource,
    row: dict,
    *,
    price: Decimal,
    original: Decimal | None,
) -> tuple[Product, bool, bool, bool]:
    """Locate an existing product or create one automatically when source.auto_create_products=True."""
    if not source.auto_create_products:
        product = _find_product(row, allow_inactive=False)
        assert product is not None
        return product, False, False, False

    product = _find_product(row, allow_inactive=True)
    if product is None and row.get("external_sku"):
        offer = (
            ProductOffer.objects.filter(store=source.store, external_sku=row["external_sku"])
            .select_related("product")
            .first()
        )
        if offer:
            product = offer.product
    if product is None and row.get("affiliate_url"):
        offer = (
            ProductOffer.objects.filter(store=source.store, affiliate_url=row["affiliate_url"])
            .select_related("product")
            .first()
        )
        if offer:
            product = offer.product

    if product is not None:
        updated_fields: list[str] = []
        if not product.is_active:
            product.is_active = True
            updated_fields.append("is_active")
        img = safe_image_url(row.get("image_url", ""))
        attrs = dict(product.attributes or {})
        if img and not attrs.get("_primary_image"):
            attrs["_primary_image"] = img
            product.attributes = attrs
            updated_fields.append("attributes")
        if updated_fields:
            product.save(update_fields=updated_fields)
        return product, False, bool(updated_fields), False

    name = (row.get("name") or row.get("name_en") or "").strip()
    if not name:
        raise FeedImportError("يلزم اسم المنتج أو معرف product_id/product_slug/gtin عند الإنشاء التلقائي.")

    category, cat_created = _resolve_or_create_category(source, row.get("category", ""))
    brand = _resolve_or_create_brand(row.get("brand", ""))
    slug_seed = row.get("product_slug") or row.get("name_en") or name
    slug = _generate_unique_slug(Product, slug_seed, "prod")
    img = safe_image_url(row.get("image_url", ""))
    attrs = {"_primary_image": img} if img else {}
    product = Product.objects.create(
        name=name[:220],
        name_en=(row.get("name_en") or "")[:220],
        slug=slug[:240],
        category=category,
        brand=brand,
        price=price,
        compare_at_price=original,
        barcode=row.get("gtin", "")[:64],
        description=row.get("description", "")[:4000],
        attributes=attrs,
        stock_quantity=50,
        is_active=True,
        warranty_info="",
    )
    return product, True, False, cat_created


DEFAULT_USD_TO_SAR_RATE = Decimal("3.75")


def _resolve_usd_to_sar_rate() -> Decimal:
    """Return configured USD->SAR rate from StoreSettings or the official SAR peg (3.75)."""
    try:
        configured = StoreSettings.get_solo().usd_rate
        if configured and configured > 0:
            return configured
    except Exception:
        pass
    return DEFAULT_USD_TO_SAR_RATE


def _validated_offer_data(
    source: FeedSource,
    row: dict,
    *,
    dry_run: bool = False,
    usd_to_sar_rate: Decimal | None = None,
) -> tuple[Product | None, ProductVariant | None, dict, bool, bool, bool]:
    raw_price = (row.get("price_sar") or "").strip()
    raw_original = (row.get("original_price_sar") or "").strip()
    explicit_currency = (row.get("currency") or "").strip().upper()
    embedded_currency = _extract_embedded_currency(raw_price) or _extract_embedded_currency(raw_original)
    currency = explicit_currency or embedded_currency or "SAR"
    convert_from_usd = currency == "USD" and bool(getattr(source, "convert_usd_to_sar", False))
    if currency != "SAR" and not convert_from_usd:
        raise FeedImportError(f"العملة ليست SAR ({currency})؛ لم تُحوّل أي عملة تلقائياً.")
    if not raw_price:
        raise FeedImportError("السعر غير موجود أو اسم عمود السعر غير مطابق.")
    try:
        price = _parse_decimal_price(raw_price, allow_empty=False)
        assert price is not None
        original = _parse_decimal_price(raw_original, allow_empty=True)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise FeedImportError(f"السعر غير صالح ({raw_price[:40]}).") from exc
    if not price.is_finite() or price <= 0 or (original is not None and (not original.is_finite() or original < 0)):
        raise FeedImportError("السعر يجب أن يكون رقماً موجباً والسعر السابق غير سالب.")

    if convert_from_usd:
        rate = usd_to_sar_rate or _resolve_usd_to_sar_rate()
        price = (price * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if original is not None:
            original = (original * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    values = {
        "affiliate_url": row.get("affiliate_url", ""),
        "price_sar": price,
        "original_price_sar": original,
        "coupon_code": row.get("coupon_code", "")[:100],
        "coupon_description": row.get("coupon_description", "")[:4000],
        "external_sku": row.get("external_sku", "")[:150],
        "asin": row.get("asin", "")[:50],
        "external_offer_id": row.get("external_offer_id", "")[:150],
        "in_stock": _parse_bool(row.get("in_stock")),
    }

    if dry_run and source.auto_create_products:
        product = _find_product(row, allow_inactive=True)
        if product is None and not (row.get("name") or row.get("name_en")):
            raise FeedImportError("يلزم اسم المنتج أو معرف product_id/product_slug/gtin عند الإنشاء التلقائي.")
        candidate = ProductOffer(product=product or Product(slug="dry-run-preview"), store=source.store, **values)
        try:
            candidate.clean()
        except ValidationError as exc:
            raise FeedImportError("بيانات العرض أو رابط التحويل لا تجتاز التحقق.") from exc
        return product, None, values, False, False, False

    product, prod_created, prod_updated, cat_created = _find_or_create_product(
        source, row, price=price, original=original
    )
    variant = None
    if row.get("variant_id"):
        variant = ProductVariant.objects.filter(pk=row["variant_id"], product=product, is_active=True).first()
        if variant is None:
            raise FeedImportError("المتغير غير موجود أو لا يتبع المنتج المحدد.")
    elif row.get("external_sku"):
        variant = ProductVariant.objects.filter(sku=row["external_sku"], product=product, is_active=True).first()

    candidate = ProductOffer(product=product, variant=variant, store=source.store, **values)
    try:
        candidate.full_clean(validate_unique=False, validate_constraints=False)
    except ValidationError as exc:
        raise FeedImportError("بيانات العرض أو رابط التحويل لا تجتاز التحقق.") from exc
    return product, variant, values, prod_created, prod_updated, cat_created


def sync_feed_source(source: FeedSource, *, dry_run: bool = False, run: FeedSyncRun | None = None) -> dict:
    """Validate and optionally upsert one feed file or HTTPS URL. Missing rows never deactivate offers."""
    if not source.enabled and not dry_run:
        raise FeedImportError("مصدر الاستيراد غير مفعّل.")
    if run is None:
        run = FeedSyncRun.objects.create(source=source)
    invalidate_category_tree = False
    try:
        rows = _read_feed(source)
        run.records_read = len(rows)
        now = timezone.now()
        errors = []
        usd_rate = _resolve_usd_to_sar_rate() if getattr(source, "convert_usd_to_sar", False) else None
        with pause_auto_seo_audits():
            for index, row in enumerate(rows, start=2):
                try:
                    if dry_run:
                        _validated_offer_data(source, row, dry_run=True, usd_to_sar_rate=usd_rate)
                        run.records_valid += 1
                        continue

                    with transaction.atomic():
                        product, variant, values, prod_created, prod_updated, cat_created = _validated_offer_data(
                            source, row, dry_run=False, usd_to_sar_rate=usd_rate
                        )
                        assert product is not None
                        if cat_created:
                            invalidate_category_tree = True
                        run.records_valid += 1
                        if prod_created:
                            run.products_created += 1
                        elif prod_updated:
                            run.products_updated += 1

                        identity: dict[str, Any] = {
                            "product": product,
                            "variant": variant,
                            "store": source.store,
                        }
                        if values["external_offer_id"]:
                            identity["external_offer_id"] = values["external_offer_id"]
                        else:
                            identity["affiliate_url"] = values["affiliate_url"]

                        offer = ProductOffer.objects.select_for_update().filter(**identity).first()
                        if offer:
                            changed_price = offer.price_sar != values["price_sar"]
                            for key, value in values.items():
                                setattr(offer, key, value)
                            offer.is_active = True
                            offer.last_synced_at = now
                            if changed_price:
                                offer.price_updated_at = now
                            offer.save()
                            run.offers_updated += 1
                        else:
                            ProductOffer.objects.create(
                                product=product, variant=variant, store=source.store,
                                **values, is_active=True, last_synced_at=now, price_updated_at=now,
                            )
                            run.offers_created += 1
                except (FeedImportError, ValidationError, ValueError) as exc:
                    run.records_rejected += 1
                    if len(errors) < 10:
                        errors.append(f"السجل {index}: {str(exc)[:120]}")

        run.status = FeedSyncRun.Status.DRY_RUN if dry_run else FeedSyncRun.Status.SUCCEEDED
        run.error_summary = "؛ ".join(errors)[:500]
        run.finished_at = now
        run.save()
        if invalidate_category_tree:
            cache.delete(CACHE_KEY_CATEGORY_TREE)
        return {
            "run_id": run.pk,
            "status": run.status,
            "records_read": run.records_read,
            "records_valid": run.records_valid,
            "products_created": run.products_created,
            "products_updated": run.products_updated,
            "offers_created": run.offers_created,
            "offers_updated": run.offers_updated,
            "records_rejected": run.records_rejected,
            "errors": errors,
        }
    except Exception as exc:
        run.status = FeedSyncRun.Status.FAILED
        run.error_summary = str(exc)[:500] if isinstance(exc, FeedImportError) else "حدث خطأ داخلي أثناء معالجة المصدر."
        run.finished_at = timezone.now()
        run.save()
        if isinstance(exc, FeedImportError):
            raise
        logger.exception("Affiliate feed import failed for source id %s", source.pk)
        raise FeedImportError("فشلت مزامنة المصدر؛ راجع سجل المزامنة للتفاصيل الآمنة.") from exc


@transaction.atomic
def create_affiliate_product_with_offer(*, data: dict[str, Any]) -> dict[str, Any]:
    """Create a Product alongside its active affiliate ProductOffer in a single atomic transaction."""
    now = timezone.now()
    name = data["name"].strip()
    name_en = (data.get("name_en") or "").strip()
    slug = _generate_unique_slug(Product, name_en or name, "prod")
    img = safe_image_url(data.get("image_url", ""))
    attrs = {"_primary_image": img} if img else {}
    product = Product.objects.create(
        name=name[:255],
        name_en=name_en[:255],
        slug=slug[:255],
        category=data["category"],
        brand=data.get("brand"),
        price=data["price_sar"],
        compare_at_price=data.get("original_price_sar"),
        barcode=(data.get("barcode") or "")[:64],
        description=(data.get("description") or "")[:4000],
        attributes=attrs,
        stock_quantity=50,
        is_active=True,
        is_featured=bool(data.get("is_featured", False)),
        is_best_seller=bool(data.get("is_best_seller", False)),
        warranty_info="",
    )
    offer = ProductOffer(
        product=product,
        store=data["store"],
        affiliate_url=data["affiliate_url"],
        price_sar=data["price_sar"],
        original_price_sar=data.get("original_price_sar"),
        coupon_code=(data.get("coupon_code") or "")[:100],
        coupon_description=(data.get("coupon_description") or "")[:4000],
        in_stock=data.get("in_stock", True),
        is_active=True,
        last_synced_at=now,
        price_updated_at=now,
    )
    offer.full_clean()
    offer.save()
    cache.delete(CACHE_KEY_CATEGORY_TREE)
    return {"product": product, "offer": offer}


def build_feed_template(fmt: str) -> tuple[str, bytes, str]:
    """Build a downloadable beauty affiliate sample feed template in csv, xml, or json format."""
    normalized_fmt = (fmt or "csv").strip().lower()
    samples = [
        {
            "name": "لاروش بوزيه سيروم فيتامين سي 30 مل",
            "name_en": "La Roche-Posay Vitamin C10 Serum 30ml",
            "category": "face-care",
            "brand": "la-roche-posay",
            "price_sar": "229.00",
            "original_price_sar": "295.00",
            "currency": "SAR",
            "affiliate_url": "https://www.goldenscent.com/sample-vitamin-c-serum",
            "coupon_code": "RAWNAQ10",
            "coupon_description": "خصم إضافي 10% على منتجات العناية بالبشرة",
            "image_url": "/assets/beauty/products/serum.svg",
            "gtin": "3337875660570",
            "in_stock": "true",
        },
        {
            "name": "سيفورا أحمر شفاه مخملي طويل الثبات",
            "name_en": "Sephora Cream Lip Stain",
            "category": "lip-makeup",
            "brand": "sephora",
            "price_sar": "75.00",
            "original_price_sar": "95.00",
            "currency": "SAR",
            "affiliate_url": "https://www.sephora.com/sa/en/sample-lip-stain",
            "coupon_code": "",
            "coupon_description": "",
            "image_url": "/assets/beauty/products/lipstick.svg",
            "gtin": "",
            "in_stock": "true",
        },
    ]
    if normalized_fmt == "csv":
        buf = io.StringIO(newline="")
        headers = list(samples[0].keys())
        writer = csv.DictWriter(buf, fieldnames=headers)
        writer.writeheader()
        writer.writerows(samples)
        return "rawnaq-affiliate-feed-template.csv", buf.getvalue().encode("utf-8-sig"), "text/csv; charset=utf-8"
    if normalized_fmt == "json":
        payload = json.dumps({"products": samples}, ensure_ascii=False, indent=2).encode("utf-8")
        return "rawnaq-affiliate-feed-template.json", payload, "application/json; charset=utf-8"
    if normalized_fmt == "xml":
        root = ET.Element("products")
        for row in samples:
            item = ET.SubElement(root, "product")
            for k, v in row.items():
                child = ET.SubElement(item, k)
                child.text = v
        xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)
        return "rawnaq-affiliate-feed-template.xml", xml_bytes, "application/xml; charset=utf-8"
    raise FeedImportError("صيغة القالب غير مدعومة؛ اختر csv أو xml أو json.")
