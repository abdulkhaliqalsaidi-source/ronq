<template>
  <main v-if="product" class="site-container product-page py-6">
    <!-- Breadcrumb -->
    <nav class="breadcrumbs d-flex flex-wrap align-center gap-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</router-link>
      <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
      <router-link :to="`/category/${product.category_slug || 'all'}`" class="text-decoration-none text-grey-darken-1">
        {{ productCategoryLabel }}
      </router-link>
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
        <div v-if="images.length > 1" class="thumbnail-row mt-3 d-flex gap-2 overflow-x-auto">
          <button v-for="img in galleryImages" :key="img.url" type="button" class="thumbnail-btn jarir-card pa-1" :class="{ active: activeImage === img.url }" @click="activeImage = img.url">
            <img :src="img.url" :alt="img.alt" class="thumb-img" />
          </button>
        </div>
      </div>

      <div class="product-summary">
        <div class="product-summary-top d-flex justify-space-between align-center mb-2">
          <router-link v-if="product.brand_name || product.brand?.slug" :to="`/brand/${product.brand?.slug || product.brand_slug || product.brand_name?.toLowerCase()}`" class="brand-badge text-caption font-weight-bold text-navy text-decoration-none">
            <img v-if="product.brand?.logo" :src="product.brand.logo" :alt="product.brand_name || product.brand?.name" style="height: 18px; width: auto; max-width: 56px; object-fit: contain;" />
            <v-icon v-else size="14" color="#9E1F63">mdi-tag-outline</v-icon>
            {{ (!isArabic && product.brand?.name_en) ? product.brand.name_en : (product.brand_name || product.brand?.name) }}
          </router-link>
          <span v-else></span>
          <div class="d-flex align-center gap-2">
            <button class="action-icon-pill text-caption d-flex align-center gap-1" :class="{ active: compared }" type="button" @click="compareStore.toggle(product)">
              <v-icon size="16">mdi-scale-balance</v-icon>
              {{ compared ? $t('product.comparedAction') : $t('product.compareAction') }}
            </button>
            <button class="action-icon-pill text-caption d-flex align-center gap-1" :class="{ active: saved }" type="button" @click="wishlistStore.toggle(product)">
              <v-icon size="16">{{ saved ? 'mdi-heart' : 'mdi-heart-outline' }}</v-icon>
              {{ saved ? $t('product.savedAction') : $t('product.saveAction') }}
            </button>
          </div>
        </div>

        <h1 class="product-title text-h5 font-weight-black text-navy mb-2">{{ productTitle }}</h1>
        <div class="d-flex flex-wrap align-center ga-3 text-caption text-grey mb-4">
          <template v-if="product.sku"><span>{{ $t('product.skuLabel') }} <strong>{{ product.sku }}</strong></span><span class="separator">•</span></template>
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
        <ProductOffers :product-slug="product.slug" @loaded="seoOffers = $event" />
      </div>
    </section>

    <!-- Book Metadata Section (if book item) -->
    <section v-if="isBook" class="book-metadata-section jarir-card bg-white pa-6 mb-8">
      <div class="d-flex flex-column flex-sm-row justify-space-between align-sm-center mb-4 pb-2 border-b">
        <h2 class="text-h6 font-weight-black text-navy mb-1">
          <v-icon size="22" color="#9E1F63" class="me-1">mdi-book-open-page-variant</v-icon>
          بطاقة معلومات الكتاب والنشر
        </h2>
        <v-btn
          v-if="bookMetadata.sample_pdf_url"
          color="#181818"
          variant="outlined"
          size="small"
          prepend-icon="mdi-file-pdf-box"
          :href="bookMetadata.sample_pdf_url"
          target="_blank"
        >
          تصفح عينة مجانية (PDF)
        </v-btn>
      </div>

      <div class="book-details-grid">
        <div class="detail-item">
          <span class="label">المؤلف:</span>
          <span class="value font-weight-bold">{{ bookMetadata.author || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">دار النشر:</span>
          <span class="value">{{ bookMetadata.publisher || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">رقم الإيداع الدولي (ISBN):</span>
          <span class="value font-mono">{{ bookMetadata.isbn || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">عدد الصفحات:</span>
          <span class="value">{{ bookMetadata.pages_count ? `${bookMetadata.pages_count} صفحة` : '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">سنة النشر:</span>
          <span class="value">{{ bookMetadata.publish_year || '—' }}</span>
        </div>
        <div class="detail-item">
          <span class="label">نوع الغلاف:</span>
          <span class="value">{{ bookMetadata.cover_type || 'غلاف عادي' }}</span>
        </div>
      </div>
    </section>

    <!-- Product Description & Specifications Grid -->
    <section class="product-details-section jarir-card bg-white pa-6 mb-8">
      <div class="product-details-grid">
        <!-- Description -->
        <div class="desc-col pe-md-6 border-md-l">
          <h2 class="text-h6 font-weight-black text-navy mb-3">{{ $t('product.descriptionHeading') }}</h2>
          <div class="product-body text-body-2 text-grey-darken-3 lh-relaxed" v-if="product.description">
            {{ product.description }}
          </div>
          <p v-else class="text-grey text-caption">{{ $t('product.noDescription') }}</p>
        </div>

        <!-- Specifications Table -->
        <div class="specs-col ps-md-6">
          <h2 class="text-h6 font-weight-black text-navy mb-3">{{ $t('product.specifications') }}</h2>
          <table class="specs-table w-100" v-if="specifications.length > 0">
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

    <!-- Unique Affiliate Editorial Content (26.B) -->
    <section v-if="hasEditorialContent" class="jarir-card bg-white pa-6 mb-8" aria-label="دليل ومراجعة المنتج">
      <h2 class="text-h6 font-weight-black text-navy mb-4">دليل الشراء والتقييم التفصيلي</h2>

      <div v-if="editorial.overview" class="mb-5">
        <h3 class="text-subtitle-1 font-weight-bold text-navy mb-2">نظرة عامة على المنتج</h3>
        <p class="text-body-2 text-grey-darken-3 lh-relaxed mb-0">{{ editorial.overview }}</p>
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

    <!-- Customer Reviews & Q&A Section -->
    <ProductReviewsSection
      :product-slug="product.slug"
      :initial-rating="product.rating_cache"
      :initial-reviews-count="product.reviews_count_cache"
    />

    <!-- Related Products Section -->
    <section v-if="relatedProducts.length > 0" class="related-section mt-10">
      <div class="d-flex justify-space-between align-center mb-4">
        <h2 class="text-h6 font-weight-black text-navy mb-0">{{ $t('product.relatedHeading') }}</h2>
        <router-link
          :to="`/category/${product.category_slug || 'all'}`"
          class="text-caption font-weight-bold text-jarir-red text-decoration-none"
        >
          {{ $t('product.viewMore') }}
        </router-link>
      </div>
      <ProductGrid :products="relatedProducts" />
    </section>

    <!-- Image Lightbox Modal -->
    <v-dialog v-model="showLightbox" max-width="800">
      <div class="lightbox-content bg-white pa-4 jarir-card position-relative text-center">
        <v-btn
          icon="mdi-close"
          variant="text"
          class="close-lightbox-btn"
          @click="showLightbox = false"
        />
        <img
          :src="activeImage || product.primary_image || '/placeholder-product.svg'"
          :alt="product.name"
          class="lightbox-img"
        />
      </div>
    </v-dialog>

  </main>

  <v-container v-else-if="loading" class="site-container py-8">
    <v-skeleton-loader type="image, article, table" />
  </v-container>

  <v-container v-else class="site-container py-8">
    <v-alert type="warning" variant="tonal">
      لم يتم العثور على المنتج المطلوب.
      <router-link to="/">العودة إلى الصفحة الرئيسية</router-link>
    </v-alert>
  </v-container>
</template>

<script setup>
import { computed, onUnmounted, ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { catalogApi } from '@/api'
import ProductGrid from '@/components/catalog/ProductGrid.vue'
import ProductReviewsSection from '@/components/catalog/ProductReviewsSection.vue'
import ProductOffers from '@/components/affiliate/ProductOffers.vue'
import { useCatalogStore } from '@/stores/catalog'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'

const route = useRoute()
const { locale } = useI18n()
const catalogStore = useCatalogStore()
const isArabic = computed(() => locale.value === 'ar')
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()

const activeImage = shallowRef('')
const relatedProducts = ref([])
const loadingRelated = shallowRef(false)
const showLightbox = shallowRef(false)
const seoOffers = ref([])

const product = computed(() => catalogStore.currentProduct)

const originalMeta = new Map()
let canonicalLink = null
let originalCanonical = null
let createdCanonical = false
let productJsonLd = null
let originalDocumentTitle = null

function setMeta(selector, attribute, value, createAttributes) {
  let element = document.head.querySelector(selector)
  if (!element) {
    element = document.createElement('meta')
    Object.entries(createAttributes).forEach(([key, val]) => element.setAttribute(key, val))
    document.head.appendChild(element)
  }
  if (!originalMeta.has(element)) originalMeta.set(element, element.getAttribute(attribute))
  element.setAttribute(attribute, value)
}

function updateProductSeo() {
  const current = product.value
  if (!current || typeof document === 'undefined') return
  const storeName = catalogStore.storeSettings?.store_name || 'رَوْنَق'
  const title = current.seo_title || `${productTitle.value} | ${storeName}`
  const description = String(current.seo_description || current.description || productTitle.value).replace(/\s+/g, ' ').slice(0, 300)
  if (originalDocumentTitle === null) originalDocumentTitle = document.title
  document.title = title
  setMeta('meta[name="description"]', 'content', description, { name: 'description' })
  setMeta('meta[name="robots"]', 'content', current.robots_directive || 'index, follow', { name: 'robots' })
  setMeta('meta[property="og:title"]', 'content', title, { property: 'og:title' })
  setMeta('meta[property="og:description"]', 'content', description, { property: 'og:description' })
  setMeta('meta[property="og:type"]', 'content', 'product', { property: 'og:type' })
  if (current.primary_image) setMeta('meta[property="og:image"]', 'content', current.primary_image, { property: 'og:image' })

  if (!canonicalLink) {
    canonicalLink = document.head.querySelector('link[rel="canonical"]')
    if (canonicalLink) originalCanonical = canonicalLink.getAttribute('href')
    else {
      canonicalLink = document.createElement('link')
      canonicalLink.rel = 'canonical'
      document.head.appendChild(canonicalLink)
      createdCanonical = true
    }
  }
  canonicalLink.href = current.canonical_url || `${window.location.origin}${route.path}`

  const schema = {
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: productTitle.value,
    description,
    image: images.value,
    sku: current.sku || undefined,
    brand: current.brand?.name ? { '@type': 'Brand', name: current.brand.name } : undefined,
  }
  const gtin = String(current.barcode || '').replace(/\s+/g, '')
  const gtinField = { 8: 'gtin8', 12: 'gtin12', 13: 'gtin13', 14: 'gtin14' }[gtin.length]
  if (gtinField && /^\d+$/.test(gtin)) schema[gtinField] = gtin
  const validOffers = seoOffers.value.filter((offer) => offer.is_stale !== true && offer.in_stock === true && Number.isFinite(Number(offer.price_sar)) && Number(offer.price_sar) > 0)
  if (validOffers.length) {
    const prices = validOffers.map((offer) => Number(offer.price_sar))
    schema.offers = {
      '@type': 'AggregateOffer',
      priceCurrency: 'SAR',
      lowPrice: Math.min(...prices).toFixed(2),
      highPrice: Math.max(...prices).toFixed(2),
      offerCount: validOffers.length,
    }
  }
  const ratingValue = Number(current.rating_cache)
  const ratingCount = Number(current.reviews_count_cache)
  if (ratingValue > 0 && ratingCount > 0) {
    schema.aggregateRating = { '@type': 'AggregateRating', ratingValue, reviewCount: ratingCount }
  }
  if (!productJsonLd) {
    productJsonLd = document.createElement('script')
    productJsonLd.type = 'application/ld+json'
    productJsonLd.dataset.productSeo = 'true'
    document.head.appendChild(productJsonLd)
  }
  productJsonLd.textContent = JSON.stringify(schema)
}

watch([product, seoOffers, isArabic], updateProductSeo, { deep: true })
onUnmounted(() => {
  originalMeta.forEach((content, element) => {
    if (content === null) element.remove()
    else element.setAttribute('content', content)
  })
  if (createdCanonical) canonicalLink?.remove()
  else if (canonicalLink && originalCanonical !== null) canonicalLink.href = originalCanonical
  else if (canonicalLink) canonicalLink.removeAttribute('href')
  productJsonLd?.remove()
  if (originalDocumentTitle !== null) document.title = originalDocumentTitle
})
const productTitle = computed(() => (!isArabic.value && product.value?.name_en) ? product.value.name_en : (product.value?.name || ''))
const productCategoryLabel = computed(() => {
  const cat = product.value?.category
  if (!isArabic.value && cat?.name_en) return cat.name_en
  return cat?.name || product.value?.category_name || (isArabic.value ? 'المنتجات' : 'Products')
})
const loading = computed(() => catalogStore.loading)

const images = computed(() => {
  const gallery = (product.value?.images || []).map((img) => img.image).filter(Boolean)
  const source = gallery.length ? gallery : [product.value?.primary_image].filter(Boolean)
  return [...new Set(source)]
})

const galleryImages = computed(() => {
  const gallery = (product.value?.images || [])
    .filter((img) => img.image)
    .map((img) => ({ url: img.image, alt: img.alt_text || product.value?.primary_image_alt || productTitle.value }))
  if (gallery.length) return gallery
  return product.value?.primary_image
    ? [{ url: product.value.primary_image, alt: product.value?.primary_image_alt || productTitle.value }]
    : []
})

const mainImageAlt = computed(() => product.value?.primary_image_alt || productTitle.value)
const editorial = computed(() => product.value?.affiliate_content || {})
const hasEditorialContent = computed(() => {
  const e = editorial.value
  return Boolean(
    e.overview
    || e.detailed_features?.length
    || e.pros?.length
    || e.cons?.length
    || e.who_should_buy
    || e.who_should_avoid
    || e.buying_advice
    || e.faqs?.length
  )
})

const isBook = computed(() => {
  return product.value?.item_type === 'book' || Boolean(product.value?.book_metadata)
})

const bookMetadata = computed(() => product.value?.book_metadata || {})

const specifications = computed(() => {
  const attrs = { ...(product.value?.attributes || {}) }
  return Object.entries(attrs).filter(([key, val]) => !String(key).startsWith('_') && val !== null && val !== '')
})

const saved = computed(() => product.value && wishlistStore.has(product.value.id))
const compared = computed(() => product.value && compareStore.has(product.value.id))

async function loadProduct(slug) {
  relatedProducts.value = []
  await catalogStore.fetchProduct(slug)
  activeImage.value = images.value[0] || ''

  if (product.value?.category_slug) {
    loadingRelated.value = true
    try {
      const { data } = await catalogApi.getProducts({ category: product.value.category_slug })
      relatedProducts.value = (data.results ?? data).filter((item) => item.id !== product.value.id).slice(0, 4)
    } catch {
      relatedProducts.value = []
    } finally {
      loadingRelated.value = false
    }
  }
}

watch(() => route.params.slug, (slug) => {
  if (slug) loadProduct(String(slug))
}, { immediate: true })
</script>

<style scoped>
.text-navy {
  color: var(--midad-text);
}
.text-jarir-red {
  color: var(--midad-primary);
}
.bg-blush-subtle {
  background-color: var(--midad-primary-light);
}

.product-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(360px, 0.9fr);
  gap: 36px;
  align-items: start;
}

.main-photo {
  border: 1px solid var(--jarir-border);
  border-radius: 16px;
  background: #F7F7F7 !important;
  padding: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 430px;
}

.main-product-img {
  width: 100%;
  max-height: 430px;
  height: 430px;
  object-fit: contain;
  display: block;
}

.warranty-radio {
  flex-shrink: 0;
  accent-color: var(--midad-primary);
}

.min-w-0 {
  min-width: 0;
}

.zoom-hint {
  position: absolute;
  bottom: 10px;
  inset-inline-end: 12px;
  background: rgba(255, 255, 255, 0.9);
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid var(--jarir-border);
  display: flex;
  align-items: center;
  gap: 4px;
  color: var(--jarir-text-muted);
}

.thumbnail-btn {
  width: 72px;
  height: 72px;
  background: #ffffff;
  border: 1px solid var(--jarir-border);
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: all 0.15s ease;
}

.thumbnail-btn.active {
  border-color: var(--midad-primary);
}

.thumb-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.action-icon-pill {
  background: var(--midad-ivory);
  border: 1px solid var(--jarir-border);
  border-radius: 16px;
  padding: 4px 10px;
  color: var(--midad-text-secondary);
  cursor: pointer;
  transition: all 0.15s ease;
}

.action-icon-pill:hover,
.action-icon-pill.active {
  background: var(--midad-primary-light);
  color: var(--midad-primary);
  border-color: var(--midad-primary-border);
}

.book-details-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (min-width: 768px) {
  .book-details-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

.detail-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.detail-item .label {
  font-size: 0.75rem;
  color: var(--jarir-text-muted);
}
.detail-item .value {
  font-size: 0.85rem;
  color: var(--midad-text);
}

.product-details-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}
@media (min-width: 768px) {
  .product-details-grid {
    grid-template-columns: 1fr 1fr;
  }
}

.specs-table th {
  width: 40%;
  text-align: right;
}

.close-lightbox-btn {
  position: absolute;
  top: 8px;
  inset-inline-end: 8px;
}

.lightbox-img {
  max-width: 100%;
  max-height: 70vh;
  object-fit: contain;
}

@media (max-width: 768px) {
  .product-layout {
    grid-template-columns: 1fr;
    gap: 20px;
  }
  .main-photo {
    min-height: 300px;
  }
  .main-product-img {
    height: 280px;
    max-height: 280px;
  }
}
</style>
