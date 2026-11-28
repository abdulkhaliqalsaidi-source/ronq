from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from typing import Any


class _JsonLdExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._in_json_ld = False
        self._buf: list[str] = []
        self.blocks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "script":
            attr_map = {k.lower(): (v or "").lower() for k, v in attrs}
            if attr_map.get("type") == "application/ld+json":
                self._in_json_ld = True
                self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "script" and self._in_json_ld:
            self._in_json_ld = False
            raw = "".join(self._buf).strip()
            if raw:
                self.blocks.append(raw)


def extract_json_ld_blocks(html: str) -> list[str]:
    parser = _JsonLdExtractor()
    parser.feed(html or "")
    return parser.blocks


def _validate_single_schema(obj: Any, index: int) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    schema_type = "Unknown"

    if not isinstance(obj, dict):
        return {
            "index": index,
            "type": schema_type,
            "valid": False,
            "errors": ["كائن JSON-LD يجب أن يكون قاموساً (JSON Object)."],
            "warnings": [],
        }

    ctx = str(obj.get("@context", ""))
    if "schema.org" not in ctx.lower():
        errors.append("الخاصية @context مفقودة أو لا تشير إلى schema.org.")

    raw_type = obj.get("@type")
    if isinstance(raw_type, list):
        schema_type = str(raw_type[0]) if raw_type else "Unknown"
    elif raw_type:
        schema_type = str(raw_type)
    else:
        errors.append("الخاصية @type مطلوبة في مخطط Schema.org.")
        return {"index": index, "type": schema_type, "valid": False, "errors": errors, "warnings": warnings}

    if schema_type == "Product":
        if not str(obj.get("name", "")).strip():
            errors.append("مخطط Product يفتقر إلى الخاصية المطلوبة name.")
        if not obj.get("image"):
            warnings.append("يُفضّل تضمين الخاصية image في مخطط Product.")
        if not str(obj.get("description", "")).strip():
            warnings.append("يُفضّل تضمين description واضح في مخطط Product.")

        offers = obj.get("offers")
        if offers is not None:
            offer_items = offers if isinstance(offers, list) else [offers]
            for offer in offer_items:
                if not isinstance(offer, dict):
                    errors.append("حقل offers يجب أن يكون كائناً أو مصفوفة كائنات.")
                    continue
                otype = offer.get("@type")
                if otype not in {"Offer", "AggregateOffer"}:
                    errors.append("حقل offers يجب أن يحمل @type من نوع Offer أو AggregateOffer.")
                if not offer.get("priceCurrency"):
                    errors.append("حقل offers يفتقر إلى priceCurrency (مثل SAR).")
                price_val = offer.get("lowPrice") if otype == "AggregateOffer" else offer.get("price")
                try:
                    if price_val is None or float(price_val) <= 0:
                        errors.append("سعر العرض في Schema يجب أن يكون قيمة رقمية موجبة وموثقة.")
                except (TypeError, ValueError):
                    errors.append("قيمة السعر في offers ليست رقماً صالحاً.")
                if "hasMerchantReturnPolicy" in offer or "shippingDetails" in offer:
                    warnings.append("تجنب إعلان سياسات شحن/إرجاع تاجر مباشر في موقع تسويق بالعمولة.")

        rating = obj.get("aggregateRating")
        if rating is not None:
            if not isinstance(rating, dict):
                errors.append("aggregateRating يجب أن يكون كائناً صالحاً.")
            else:
                try:
                    rv = float(rating.get("ratingValue", 0))
                    rc = int(rating.get("reviewCount") or rating.get("ratingCount") or 0)
                    if rv <= 0 or rc <= 0:
                        errors.append("لا يجوز تضمين aggregateRating بتقييم أو عدد تقييمات صفري/وهمي.")
                except (TypeError, ValueError):
                    errors.append("قيم aggregateRating غير رقمية.")

    elif schema_type == "BreadcrumbList":
        elements = obj.get("itemListElement")
        if not isinstance(elements, list) or not elements:
            errors.append("BreadcrumbList يجب أن يحتوي itemListElement غير فارغ.")
        else:
            for pos, item in enumerate(elements, start=1):
                if not isinstance(item, dict) or not item.get("name"):
                    errors.append(f"العنصر #{pos} في BreadcrumbList يفتقر إلى name.")

    elif schema_type in {"Article", "BlogPosting", "NewsArticle"}:
        if not str(obj.get("headline", "")).strip():
            errors.append(f"{schema_type} يتطلب الخاصية headline.")
        if not obj.get("author"):
            warnings.append(f"يُنصح بتضمين author في {schema_type}.")
        if not obj.get("datePublished"):
            warnings.append(f"يُنصح بتضمين datePublished في {schema_type}.")

    elif schema_type == "FAQPage":
        entities = obj.get("mainEntity")
        if not isinstance(entities, list) or not entities:
            errors.append("FAQPage يتطلب مصفوفة mainEntity بالأسئلة والإجابات.")

    elif schema_type == "WebSite":
        if not obj.get("url") or not obj.get("name"):
            errors.append("WebSite يتطلب name و url.")

    elif schema_type == "Organization":
        if not obj.get("name"):
            errors.append("Organization يتطلب name.")

    return {
        "index": index,
        "type": schema_type,
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def validate_json_ld_payload(raw_json: str) -> dict[str, Any]:
    """Validate a raw JSON-LD string (single object, list, or @graph)."""
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return {
            "valid": False,
            "types": [],
            "results": [
                {
                    "index": 0,
                    "type": "InvalidJSON",
                    "valid": False,
                    "errors": [f"خطأ صياغة JSON: {exc.msg} (السطر {exc.lineno})"],
                    "warnings": [],
                }
            ],
        }

    items: list[Any] = []
    if isinstance(parsed, list):
        items = parsed
    elif isinstance(parsed, dict) and isinstance(parsed.get("@graph"), list):
        items = parsed["@graph"]
    else:
        items = [parsed]

    results = [_validate_single_schema(item, idx) for idx, item in enumerate(items)]
    return {
        "valid": all(r["valid"] for r in results) if results else False,
        "types": [r["type"] for r in results],
        "results": results,
    }


def validate_html_structured_data(html: str) -> dict[str, Any]:
    """Extract and validate all JSON-LD scripts found in an HTML document."""
    blocks = extract_json_ld_blocks(html)
    if not blocks:
        return {
            "has_structured_data": False,
            "valid": True,
            "types": [],
            "errors": [],
            "warnings": [],
            "blocks": [],
        }

    all_types: list[str] = []
    all_errors: list[str] = []
    all_warnings: list[str] = []
    block_reports: list[dict[str, Any]] = []
    for block_idx, raw in enumerate(blocks):
        report = validate_json_ld_payload(raw)
        block_reports.append({"block_index": block_idx, **report})
        all_types.extend(report["types"])
        for res in report["results"]:
            all_errors.extend(res["errors"])
            all_warnings.extend(res["warnings"])

    return {
        "has_structured_data": True,
        "valid": len(all_errors) == 0,
        "types": all_types,
        "errors": all_errors,
        "warnings": all_warnings,
        "blocks": block_reports,
    }
