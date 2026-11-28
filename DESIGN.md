# Design system

MIDAD Beauty (`مِداد`) is a Saudi & GCC affiliate price-comparison guide for Beauty, Skincare, Supplements, Perfumes, and Fashion.

## Visual language

- Deep Plum `#4A1942` primary brand color; `#361230` pressed/hover state; blush tint `#FDF0F8` for soft surfaces.
- Muted Gold `#C9A96E` luxury accent (`#B8955A` hover, `#FDF8F0` warm cream surface).
- Dusty Rose `#8B4A6B` secondary brand accent (`#F9EEF5` subtle tint).
- Warm Ivory `#FAF7F5` page background with crisp `#FFFFFF` product and comparison cards and warm rose-taupe `#E8D5CF` borders.
- Warm Espresso `#2C1810` primary typography and `#6B4A3A` / `#8A7060` supporting text.
- Tajawal for Arabic headings and interface copy, with a clean sans-serif fallback.
- Full Arabic RTL default layout (with English LTR toggle), centered 1240px desktop container, and responsive mobile gutters.
- Storefront order: utility bar, logo/search/actions, mega category navigation, category shortcuts, discovery pills, featured partner offers, spotlight promo cards, official brands, best sellers, department carousels, top picks, and affiliate transparency guide.
- Product cards highlight clear product imagery, compact Arabic/English titles, lowest partner price in SAR (`best_price_sar`), offer count, and direct comparison links — with zero cart or direct checkout flows.

## Constraints

Preserve the affiliate-only architecture (partner offer comparison and `/go/{id}` click tracking without direct cart/checkout). Maintain responsive category/product grids, readable Arabic RTL and English LTR typography, WCAG AA contrast, and visible keyboard focus outlines.
