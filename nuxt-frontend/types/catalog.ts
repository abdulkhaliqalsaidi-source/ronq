export interface StoreSettings {
  store_name?: string
  store_name_en?: string
  tagline?: string
  currency?: string
  operating_country?: string
  logo?: string | null
  favicon?: string | null
  primary_color?: string
  phone?: string
  email?: string
  address?: string
  affiliate_disclosure_short?: string
  [key: string]: unknown
}

export interface Category {
  id: number
  name: string
  name_en?: string
  slug: string
  parent?: number | null
  parent_name?: string
  children?: Category[]
  image?: string | null
  image_alt?: string
  icon?: string | null
  icon_name?: string
  description?: string
  seo_title?: string
  seo_description?: string
  canonical_url?: string
  robots_directive?: string
  focus_keyword?: string
  product_count?: number
  count?: number
  is_active?: boolean
}

export interface Brand {
  id: number
  name: string
  name_en?: string
  slug: string
  image?: string | null
  logo?: string | null
  banner?: string | null
  description?: string
  seo_title?: string
  seo_description?: string
  canonical_url?: string
  robots_directive?: string
  product_count?: number
  is_featured?: boolean
  is_active?: boolean
}

export interface ProductImage {
  id?: number
  image: string
  alt_text?: string
  sort_order?: number
}

export interface ProductVariant {
  id: number
  title: string
  sku?: string
  attributes?: Record<string, string>
}

export interface AffiliateSummary {
  best_price_sar?: number | string | null
  lowest_price?: number | string | null
  highest_price?: number | string | null
  currency?: string
  offer_count?: number
  in_stock_count?: number
  stores_count?: number
  has_coupon?: boolean
  click_url?: string | null
  primary_store_name?: string | null
}

export interface AffiliateContent {
  editorial_overview?: string
  detailed_features?: string[]
  pros?: string[]
  cons?: string[]
  who_should_buy?: string
  who_should_avoid?: string
  alternatives?: string[]
  buying_advice?: string
  faqs?: Array<{ question: string; answer: string }>
}

export interface Product {
  id: number
  name: string
  name_en?: string
  slug: string
  sku?: string
  barcode?: string
  item_type?: string
  book_metadata?: Record<string, unknown> | null
  description?: string
  short_description?: string
  brand?: number | Brand | null
  brand_name?: string
  brand_slug?: string
  category?: number | Category | null
  category_name?: string
  category_slug?: string
  primary_image?: string | null
  primary_image_alt?: string
  images?: ProductImage[]
  variants?: ProductVariant[]
  attributes?: Record<string, unknown>
  specifications?: Record<string, string>
  rating_average?: number | string
  rating_count?: number
  rating_cache?: number | string
  reviews_count_cache?: number
  best_original_price_sar?: number | string | null
  affiliate_summary?: AffiliateSummary | null
  affiliate_content?: AffiliateContent | null
  seo_title?: string
  seo_description?: string
  canonical_url?: string
  robots_directive?: string
  focus_keyword?: string
  is_active?: boolean
  is_featured?: boolean
  [key: string]: unknown
}

export interface AffiliateStoreInfo {
  id?: number
  name: string
  slug?: string
  network?: string
  logo?: string | null
  website?: string
}

export interface AffiliateOffer {
  id: number
  store: AffiliateStoreInfo
  price_sar?: number | string | null
  original_price_sar?: number | string | null
  price?: number | string | null
  original_price?: number | string | null
  currency?: string
  in_stock?: boolean | null
  coupon_code?: string
  coupon_description?: string
  redirect_url: string
  click_url?: string
  last_synced_at?: string
  is_stale?: boolean
  shipping_info?: string
  notes?: string
  priority_score?: number
}

export interface HeroBanner {
  id: number
  title: string
  subtitle?: string
  image: string
  image_desktop?: string
  image_mobile?: string
  link_url?: string
  cta_text?: string
  sort_order?: number
}

export interface PromoBanner {
  id: number
  title: string
  image: string
  link_url?: string
  position?: string
}

export interface StaticPageData {
  id?: number
  slug: string
  title: string
  title_en?: string
  content: string
  content_en?: string
  page_type?: 'static' | 'landing'
  meta_title?: string
  meta_description?: string
  canonical_url?: string
  robots_directive?: string
  focus_keyword?: string
}

export interface BlogArticle {
  id: number
  title: string
  title_en?: string
  slug: string
  excerpt?: string
  content?: string
  content_en?: string
  featured_image?: string | null
  featured_image_alt?: string
  author_name?: string
  category?: number | null
  category_name?: string
  category_slug?: string
  published_at?: string | null
  has_affiliate_disclosure?: boolean
  related_products?: number[]
  related_products_summary?: Array<{ id: number; name: string; slug: string }>
  faqs?: Array<{ question: string; answer: string }>
  seo_title?: string
  seo_description?: string
  canonical_url?: string
  robots_directive?: string
  focus_keyword?: string
  is_published?: boolean
  [key: string]: unknown
}
