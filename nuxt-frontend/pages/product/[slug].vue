<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { affiliateApi, catalogApi } from '~/composables/useApi'
import { usePageSeo } from '~/composables/usePageSeo'
import { useCatalogStore } from '~/stores/catalog'
import { useWishlistStore } from '~/stores/wishlist'
import { useCompareStore } from '~/stores/compare'
import ProductGrid from '~/components/catalog/ProductGrid.vue'
import ProductReviewsSection from '~/components/catalog/ProductReviewsSection.vue'
import ProductOffers from '~/components/affiliate/ProductOffers.vue'
import type { AffiliateOffer, Brand, Category, Product } from '~/types/catalog'
import type { PaginatedResponse } from '~/types/admin'

const route = useRoute()
const { isArabic } = useAppLocale()
const catalogStore = useCatalogStore()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const config = useRuntimeConfig()

const slug = computed(() => String(route.params.slug || ''))
const activeImage = shallowRef('')
const showLightbox = shallowRef(false)
const liveOffers = ref<AffiliateOffer[]>([])

const { data: productBundle, pending: loading, error: loadError } = await useAsyncData(
  () => `product-ssr:${slug.value}`,
  async () => {
    if (!slug.value) return null
    try {
      const { data: prod } = await catalogApi.getProduct(slug.value)
      const [offersRes, relatedRes] = await Promise.allSettled([
        affiliateApi.getProductOffers(slug.value),
        prod.category_slug ? catalogApi.getProducts({ category: prod.category_slug }) : Promise.resolve({ data: [] }),
      ])
      const offers =
        offersRes.status === 'fulfilled' && Array.isArray(offersRes.value.data?.offers)
          ? offersRes.value.data.offers
          : []
      let related: Product[] = []
      if (relatedRes.status === 'fulfilled') {
        const raw = relatedRes.value.data as Product[] | PaginatedResponse<Product>
        const list = Array.isArray(raw) ? raw : raw.results || []
        related = list.filter((item) => item.id !== prod.id).slice(0, 4)
      }
      catalogStore.currentProduct = prod
      return { product: prod, offers, related }
    } catch {
      return null
    }
  },
  { watch: [slug] }
)

if (!loading.value && (!productBundle.value?.product || loadError.value)) {
  setResponseStatus(404)
}

const product = computed<Product | null>(() => productBundle.value?.product || null)
const initialOffers = computed<AffiliateOffer[]>(() => productBundle.value?.offers || [])
const relatedProducts = computed<Product[]>(() => productBundle.value?.related || [])
const activeOffers = computed<AffiliateOffer[]>(() => (liveOffers.value.length ? liveOffers.value : initialOffers.value))

const productTitle = computed(() =>
  !isArabic.value && product.value?.name_en ? product.value.name_en : (product.value?.name || '')
)

const productCategoryLabel = computed(() => {
  const cat = product.value?.category as Category | null | undefined
  if (cat && typeof cat === 'object') {
    if (!isArabic.value && cat.name_en) return cat.name_en
    return cat.name
  }
  return product.value?.category_name || (isArabic.value ? 'المنتجات' : 'Products')
})

const productBrandObj = computed<Brand | null>(() =>
  product.value?.brand && typeof product.value.brand === 'object' ? (product.value.brand as Brand) : null
)

const images = computed(() => {
  const gallery = (product.value?.images || []).map((img) => img.image).filter(Boolean)
  const source = gallery.length ? gallery : [product.value?.primary_image].filter((x): x is string => Boolean(x))
  return [...new Set(source)]
})

const galleryImages = computed(() => {
  const gallery = (product.value?.images || [])
    .filter((img) => img.image)
    .map((img) => ({
      url: img.image,
      alt: img.alt_text || product.value?.primary_image_alt || productTitle.value,
    }))
  if (gallery.length) return gallery
  return product.value?.primary_image
    ? [{ url: product.value.primary_image, alt: product.value?.primary_image_alt || productTitle.value }]
    : []
})

const mainImageAlt = computed(() => product.value?.primary_image_alt || productTitle.value)

const productJsonLd = computed<Record<string, unknown>[]>(() => {
  const current = product.value
  if (!current) return []
  const description = String(current.seo_description || current.description || productTitle.value).replace(/\s+/g, ' ').slice(0, 300)
  const siteUrl = String(config.public.siteUrl || '').replace(/\/$/, '')
  const pageUrl = `${siteUrl}${route.path}`

  const schema: Record<string, unknown> = {
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: productTitle.value,
    description,
    image: images.value,
    url: current.canonical_url || pageUrl,
  }
  if (current.sku) schema.sku = current.sku
  if (productBrandObj.value?.name || current.brand_name) {
    schema.brand = { '@type': 'Brand', name: productBrandObj.value?.name || current.brand_name }
  }
  const gtin = String(current.barcode || '').replace(/\s+/g, '')
  const gtinField = ({ 8: 'gtin8', 12: 'gtin12', 13: 'gtin13', 14: 'gtin14' } as Record<number, string>)[gtin.length]
  if (gtinField && /^\d+$/.test(gtin)) schema[gtinField] = gtin

  const validOffers = activeOffers.value.filter(
    (offer) =>
      offer.is_stale !== true &&
      offer.in_stock === true &&
      Number.isFinite(Number(offer.price_sar ?? offer.price)) &&
      Number(offer.price_sar ?? offer.price) > 0
  )
  if (validOffers.length) {
    const prices = validOffers.map((offer) => Number(offer.price_sar ?? offer.price))
    schema.offers = {
      '@type': 'AggregateOffer',
      priceCurrency: 'SAR',
      lowPrice: Math.min(...prices).toFixed(2),
      highPrice: Math.max(...prices).toFixed(2),
      offerCount: validOffers.length,
    }
  }
  const ratingValue = Number(current.rating_cache || 0)
  const ratingCount = Number(current.reviews_count_cache || 0)
  if (ratingValue > 0 && ratingCount > 0) {
    schema.aggregateRating = { '@type': 'AggregateRating', ratingValue, reviewCount: ratingCount }
  }

  const breadcrumbSchema = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'الرئيسية', item: `${siteUrl}/` },
      { '@type': 'ListItem', position: 2, name: productCategoryLabel.value, item: `${siteUrl}/category/${current.category_slug || 'all'}` },
      { '@type': 'ListItem', position: 3, name: productTitle.value, item: current.canonical_url || pageUrl },
    ],
  }
  return [schema, breadcrumbSchema]
})

const { refreshSeo } = usePageSeo(() => {
  const current = product.value
  if (!current) {
    return { title: 'المنتج غير موجود — رَوْنَق', robots: 'noindex, nofollow' }
  }
  const storeName = String(catalogStore.storeSettings?.store_name || 'رَوْنَق')
  return {
    title: current.seo_title || `${productTitle.value} | ${storeName}`,
    description: String(current.seo_description || current.description || productTitle.value).replace(/\s+/g, ' ').slice(0, 300),
    robots: current.robots_directive || 'index, follow',
    canonical: current.canonical_url || undefined,
    og_type: 'product',
    og_image: current.primary_image || undefined,
    schemas: productJsonLd.value,
  }
})

await useAsyncData(() => `product-meta:${slug.value}`, () => refreshSeo(), { watch: [slug] })

const editorial = computed(() => product.value?.affiliate_content || {})
const editorialOverview = computed(() => editorial.value.editorial_overview || (editorial.value as { overview?: string }).overview || '')
const hasEditorialContent = computed(() => {
  const e = editorial.value
  return Boolean(
    editorialOverview.value ||
      e.detailed_features?.length ||
      e.pros?.length ||
      e.cons?.length ||
      e.who_should_buy ||
      e.who_should_avoid ||
      e.buying_advice ||
      e.faqs?.length
  )
})

const isBook = computed(() => product.value?.item_type === 'book' || Boolean(product.value?.book_metadata))
const bookMetadata = computed(() => (product.value?.book_metadata || {}) as Record<string, string | number | undefined>)

const specifications = computed(() => {
  const attrs = { ...(product.value?.attributes || {}) }
  return Object.entries(attrs).filter(([key, val]) => !String(key).startsWith('_') && val !== null && val !== '')
})

const saved = computed(() => Boolean(product.value && wishlistStore.has(product.value.id)))
const compared = computed(() => Boolean(product.value && compareStore.has(product.value.id)))
</script>

<template>
  <main v-if="product" class="site-container product-page py-6">
    <nav class="breadcrumbs d-flex flex-wrap align-center ga-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</NuxtLink>
      <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
      <NuxtLink :to="`/category/${product.category_slug || 'all'}`" class="text-decoration-none text-grey-darken-1">
        {{ productCategoryLabel }}
      </NuxtLink>
      <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
      <span class="text-navy font-weight-bold">{{ productTitle }}</span>
    </nav>

    <section class="product-layout mb-8">
      <div class="product-gallery">
        <div class="main-photo jarir-card bg-white position-relative overflow-hidden cursor-pointer" @click="showLightbox = true">
          <img :src="activeImage || product.primary_image || '/placeholder-product.svg'" :alt="mainImageAlt" class="main-product-img" />
          <div class="zoom-hint">
            <v-icon size="18">mdi-magnify-plus-outline</v-icon>
            <span class="text-caption">{{ $t('product.zoomHint') }}</span>
          </div>
        </div>
        <div v-if="images.length > 1" class="thumbnail-row mt-3 d-flex ga-2 overflow-x-auto">
          <button
            v-for="img in galleryImages"
            :key="img.url"
            type="button"
            class="thumbnail-btn jarir-card pa-1"
            :class="{ active: activeImage === img.url }"
            @click="activeImage = img.url"
          >
            <img :src="img.url" :alt="img.alt" class="thumb-img" />
          </button>
        </div>
      </div>

      <div class="product-summary">
        <div class="product-summary-top d-flex justify-space-between align-center mb-2">
          <NuxtLink
            v-if="product.brand_name || productBrandObj?.slug"
            :to="`/brand/${productBrandObj?.slug || product.brand_slug || product.brand_name?.toLowerCase()}`"
            class="brand-badge text-caption font-weight-bold text-navy text-decoration-none"
          >
            <img v-if="productBrandObj?.logo" :src="productBrandObj.logo" :alt="product.brand_name || productBrandObj.name" style="height: 18px; width: auto; max-width: 56px; object-fit: contain;" />
            <v-icon v-else size="14" color="#9E1F63">mdi-tag-outline</v-icon>
            {{ !isArabic && productBrandObj?.name_en ? productBrandObj.name_en : (product.brand_name || productBrandObj?.name) }}
          </NuxtLink>
          <span v-else />
          <div class="d-flex align-center ga-2">
            <button class="action-icon-pill text-caption d-flex align-center ga-1" :class="{ active: compared }" type="button" @click="compareStore.toggle(product)">
              <v-icon size="16">mdi-scale-balance</v-icon>
              {{ compared ? $t('product.comparedAction') : $t('product.compareAction') }}
            </button>
            <button class="action-icon-pill text-caption d-flex align-center ga-1" :class="{ active: saved }" type="button" @click="wishlistStore.toggle(product)">
              <v-icon size="16">{{ saved ? 'mdi-heart' : 'mdi-heart-outline' }}</v-icon>
              {{ saved ? $t('product.savedAction') : $t('product.saveAction') }}
            </button>
          </div>
        </div>

        <h1 class="product-title text-h5 font-weight-black text-navy mb-2">{{ productTitle }}</h1>
        <div class="d-flex flex-wrap align-center ga-3 text-caption text-grey mb-4">
          <template v-if="product.sku">
            <span>{{ $t('product.skuLabel') }} <strong>{{ product.sku }}</strong></span>
            <span class="separator">•</span>
          </template>
          <div class="d-flex align-center ga-1">
            <v-icon size="15" color="#D4AF37">mdi-star</v-icon>
            <span class="font-weight-bold text-navy">{{ Number(product.rating_cache || 0).toFixed(1) }}</span>
            <span>{{ $t('product.ratingCount', { count: product.reviews_count_cache || 0 }) }}</span>
          </div>
        </div>

        <div class="affiliate-summary-card jarir-card bg-blush-subtle pa-4 mb-4">
          <div class="d-flex align-center ga-2 mb-2">
            <v-icon color="#9E1F63">mdi-store-search-outline</v-icon>
            <strong class="text-body-2 text-navy">{{ $t('affiliate.comparePrices') }}</strong>
          </div>
          <p class="text-caption text-grey-darken-1 mb-0">{{ $t('affiliate.disclosure') }}</p>
        </div>
        <ProductOffers :product-slug="product.slug" :initial-offers="initialOffers" @loaded="liveOffers = $event" />
      </div>
    </section>

    <section v-if="isBook" class="book-metadata-section jarir-card bg-white pa-6 mb-8">
      <div class="d-flex flex-column flex-sm-row justify-space-between align-sm-center mb-4 pb-2 border-b">
        <h2 class="text-h6 font-weight-black text-navy mb-1">
          <v-icon size="22" color="#9E1F63" class="me-1">mdi-book-open-page-variant</v-icon>
          بطاقة معلومات الكتاب والنشر
        </h2>
        <v-btn v-if="bookMetadata.sample_pdf_url" color="#181818" variant="outlined" size="small" prepend-icon="mdi-file-pdf-box" :href="String(bookMetadata.sample_pdf_url)" target="_blank">
          تصفح عينة مجانية (PDF)
        </v-btn>
      </div>
      <div class="book-details-grid">
        <div class="detail-item"><span class="label">المؤلف:</span><span class="value font-weight-bold">{{ bookMetadata.author || '—' }}</span></div>
        <div class="detail-item"><span class="label">دار النشر:</span><span class="value">{{ bookMetadata.publisher || '—' }}</span></div>
        <div class="detail-item"><span class="label">رقم الإيداع الدولي (ISBN):</span><span class="value font-mono">{{ bookMetadata.isbn || '—' }}</span></div>
        <div class="detail-item"><span class="label">عدد الصفحات:</span><span class="value">{{ bookMetadata.pages_count ? `${bookMetadata.pages_count} صفحة` : '—' }}</span></div>
        <div class="detail-item"><span class="label">سنة النشر:</span><span class="value">{{ bookMetadata.publish_year || '—' }}</span></div>
        <div class="detail-item"><span class="label">نوع الغلاف:</span><span class="value">{{ bookMetadata.cover_type || 'غلاف عادي' }}</span></div>
      </div>
    </section>

    <section class="product-details-section jarir-card bg-white pa-6 mb-8">
      <div class="product-details-grid">
        <div class="desc-col pe-md-6 border-md-l">
          <h2 class="text-h6 font-weight-black text-navy mb-3">{{ $t('product.descriptionHeading') }}</h2>
          <div v-if="product.description" class="product-body text-body-2 text-grey-darken-3 lh-relaxed">
            {{ product.description }}
          </div>
          <p v-else class="text-grey text-caption">{{ $t('product.noDescription') }}</p>
        </div>

        <div class="specs-col ps-md-6">
          <h2 class="text-h6 font-weight-black text-navy mb-3">{{ $t('product.specifications') }}</h2>
          <table v-if="specifications.length > 0" class="specs-table w-100">
            <tbody>
              <tr v-for="[key, val] in specifications" :key="key">
                <th class="text-caption text-grey-darken-1 font-weight-medium py-2 pe-3 border-b">{{ key }}</th>
                <td class="text-caption text-navy font-weight-bold py-2 border-b">{{ val }}</td>
              </tr>
            </tbody>
          </table>
          <p v-else class="text-grey text-caption">المواصفات الأساسية مطابقة للمعيار الرسمي من العلامة التجارية.</p>
        </div>
      </div>
    </section>

    <section v-if="hasEditorialContent" class="jarir-card bg-white pa-6 mb-8" aria-label="دليل ومراجعة المنتج">
      <h2 class="text-h6 font-weight-black text-navy mb-4">دليل الشراء والتقييم التفصيلي</h2>

      <div v-if="editorialOverview" class="mb-5">
        <h3 class="text-subtitle-1 font-weight-bold text-navy mb-2">نظرة عامة على المنتج</h3>
        <p class="text-body-2 text-grey-darken-3 lh-relaxed mb-0">{{ editorialOverview }}</p>
      </div>

      <div v-if="editorial.detailed_features?.length" class="mb-5">
        <h3 class="text-subtitle-1 font-weight-bold text-navy mb-2">أبرز المميزات التفصيلية</h3>
        <ul class="ps-5 text-body-2 text-grey-darken-3">
          <li v-for="(feat, idx) in editorial.detailed_features" :key="idx" class="mb-1">{{ feat }}</li>
        </ul>
      </div>

      <v-row v-if="editorial.pros?.length || editorial.cons?.length" class="mb-4">
        <v-col v-if="editorial.pros?.length" cols="12" md="6">
          <div class="pa-4 rounded-lg border" style="background: #ECFDF3; border-color: #BBF7D0 !important;">
            <h3 class="text-subtitle-2 font-weight-black text-success mb-2">المميزات</h3>
            <ul class="ps-4 text-body-2 mb-0">
              <li v-for="(pro, idx) in editorial.pros" :key="idx" class="mb-1">{{ pro }}</li>
            </ul>
          </div>
        </v-col>
        <v-col v-if="editorial.cons?.length" cols="12" md="6">
          <div class="pa-4 rounded-lg border" style="background: #FEF2F2; border-color: #FECACA !important;">
            <h3 class="text-subtitle-2 font-weight-black text-error mb-2">العيوب والملاحظات</h3>
            <ul class="ps-4 text-body-2 mb-0">
              <li v-for="(con, idx) in editorial.cons" :key="idx" class="mb-1">{{ con }}</li>
            </ul>
          </div>
        </v-col>
      </v-row>

      <v-row v-if="editorial.who_should_buy || editorial.who_should_avoid" class="mb-4">
        <v-col v-if="editorial.who_should_buy" cols="12" md="6">
          <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">لمن يناسب هذا المنتج؟</h3>
          <p class="text-body-2 text-grey-darken-3 mb-0">{{ editorial.who_should_buy }}</p>
        </v-col>
        <v-col v-if="editorial.who_should_avoid" cols="12" md="6">
          <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">متى يُنصح بتجنبه؟</h3>
          <p class="text-body-2 text-grey-darken-3 mb-0">{{ editorial.who_should_avoid }}</p>
        </v-col>
      </v-row>

      <div v-if="editorial.buying_advice" class="mb-5 pa-4 rounded-lg bg-blush-subtle">
        <h3 class="text-subtitle-2 font-weight-black text-navy mb-1">نصيحة الشراء والمقارنة</h3>
        <p class="text-body-2 text-grey-darken-3 mb-0">{{ editorial.buying_advice }}</p>
      </div>

      <div v-if="editorial.faqs?.length">
        <h3 class="text-subtitle-1 font-weight-bold text-navy mb-3">الأسئلة الشائعة حول المنتج</h3>
        <div v-for="(faq, idx) in editorial.faqs" :key="idx" class="mb-3 pb-3 border-b">
          <div class="text-subtitle-2 font-weight-bold text-navy mb-1">{{ faq.question }}</div>
          <p class="text-body-2 text-grey-darken-2 mb-0">{{ faq.answer }}</p>
        </div>
      </div>
    </section>

    <ProductReviewsSection :product-slug="product.slug" :initial-rating="product.rating_cache" :initial-reviews-count="product.reviews_count_cache" />

    <section v-if="relatedProducts.length > 0" class="related-section mt-10">
      <div class="d-flex justify-space-between align-center mb-4">
        <h2 class="text-h6 font-weight-black text-navy mb-0">{{ $t('product.relatedHeading') }}</h2>
        <NuxtLink :to="`/category/${product.category_slug || 'all'}`" class="text-caption font-weight-bold text-jarir-red text-decoration-none">
          {{ $t('product.viewMore') }}
        </NuxtLink>
      </div>
      <ProductGrid :products="relatedProducts" />
    </section>

    <v-dialog v-model="showLightbox" max-width="800">
      <div class="lightbox-content bg-white pa-4 jarir-card position-relative text-center">
        <v-btn icon="mdi-close" variant="text" class="close-lightbox-btn" @click="showLightbox = false" />
        <img :src="activeImage || product.primary_image || '/placeholder-product.svg'" :alt="mainImageAlt" class="lightbox-img" />
      </div>
    </v-dialog>
  </main>

  <v-container v-else-if="loading" class="site-container py-8">
    <v-skeleton-loader type="image, article, table" />
  </v-container>

  <v-container v-else class="site-container py-8">
    <v-alert type="warning" variant="tonal">
      لم يتم العثور على المنتج المطلوب.
      <NuxtLink to="/">العودة إلى الصفحة الرئيسية</NuxtLink>
    </v-alert>
  </v-container>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
.text-jarir-red { color: var(--midad-primary); }
.bg-blush-subtle { background-color: var(--midad-primary-light); }
.product-layout { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(360px, 0.9fr); gap: 36px; align-items: start; }
.main-photo { border: 1px solid var(--jarir-border); border-radius: 16px; background: #F7F7F7 !important; padding: 24px; display: flex; align-items: center; justify-content: center; min-height: 430px; }
.main-product-img { width: 100%; max-height: 430px; height: 430px; object-fit: contain; display: block; }
.min-w-0 { min-width: 0; }
.zoom-hint { position: absolute; bottom: 10px; inset-inline-end: 12px; background: rgba(255, 255, 255, 0.9); padding: 4px 8px; border-radius: 4px; border: 1px solid var(--jarir-border); display: flex; align-items: center; gap: 4px; color: var(--jarir-text-muted); }
.thumbnail-btn { width: 72px; height: 72px; background: #ffffff; border: 1px solid var(--jarir-border); cursor: pointer; display: grid; place-items: center; transition: all 0.15s ease; }
.thumbnail-btn.active { border-color: var(--midad-primary); }
.thumb-img { max-width: 100%; max-height: 100%; object-fit: contain; }
.action-icon-pill { background: var(--midad-ivory); border: 1px solid var(--jarir-border); border-radius: 16px; padding: 4px 10px; color: var(--midad-text-secondary); cursor: pointer; transition: all 0.15s ease; }
.action-icon-pill:hover, .action-icon-pill.active { background: var(--midad-primary-light); color: var(--midad-primary); border-color: var(--midad-primary-border); }
.book-details-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
@media (min-width: 768px) { .book-details-grid { grid-template-columns: repeat(3, 1fr); } }
.detail-item { display: flex; flex-direction: column; gap: 2px; }
.detail-item .label { font-size: 0.75rem; color: var(--jarir-text-muted); }
.detail-item .value { font-size: 0.85rem; color: var(--midad-text); }
.product-details-grid { display: grid; grid-template-columns: 1fr; gap: 24px; }
@media (min-width: 768px) { .product-details-grid { grid-template-columns: 1fr 1fr; } }
.specs-table th { width: 40%; text-align: right; }
.close-lightbox-btn { position: absolute; top: 8px; inset-inline-end: 8px; }
.lightbox-img { max-width: 100%; max-height: 70vh; object-fit: contain; }
@media (max-width: 768px) {
  .product-layout { grid-template-columns: 1fr; gap: 20px; }
  .main-photo { min-height: 300px; }
  .main-product-img { height: 280px; max-height: 280px; }
}
</style>
