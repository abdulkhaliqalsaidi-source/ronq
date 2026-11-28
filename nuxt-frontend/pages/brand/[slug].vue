<script setup lang="ts">
import { computed, ref, shallowRef } from 'vue'
import { catalogApi } from '~/composables/useApi'
import { useCatalogStore } from '~/stores/catalog'
import { usePageSeo } from '~/composables/usePageSeo'
import ProductCard from '~/components/ProductCard.vue'
import type { Product } from '~/types/catalog'
import type { PaginatedResponse } from '~/types/admin'

const route = useRoute()
const catalogStore = useCatalogStore()

const brandSlug = computed(() => String(route.params.slug || 'sephora'))
const selectedCategory = shallowRef('all')
const sortBy = shallowRef<'featured' | 'offer_price_asc' | 'offer_price_desc' | 'rating'>('featured')

const brandMap: Record<string, { name: string; icon: string }> = {
  sephora: { name: 'Sephora', icon: 'mdi-lipstick' },
  iherb: { name: 'iHerb', icon: 'mdi-pill' },
  'golden-scent': { name: 'Golden Scent', icon: 'mdi-spray' },
  namshi: { name: 'Namshi', icon: 'mdi-tshirt-crew-outline' },
  loreal: { name: "L'Oréal", icon: 'mdi-bottle-tonic-outline' },
  mac: { name: 'MAC Cosmetics', icon: 'mdi-brush' },
  dior: { name: 'Dior', icon: 'mdi-spray' },
  chanel: { name: 'Chanel', icon: 'mdi-spray' },
  nivea: { name: 'Nivea', icon: 'mdi-lotion-outline' },
  'la-roche-posay': { name: 'La Roche-Posay', icon: 'mdi-bottle-tonic-plus-outline' },
  cetaphil: { name: 'Cetaphil', icon: 'mdi-bottle-tonic-outline' },
  myprotein: { name: 'Myprotein', icon: 'mdi-arm-flex-outline' },
  'huda-beauty': { name: 'Huda Beauty', icon: 'mdi-face-woman-shimmer-outline' },
  nars: { name: 'NARS', icon: 'mdi-brush' },
  'charlotte-tilbury': { name: 'Charlotte Tilbury', icon: 'mdi-lipstick' },
  flormar: { name: 'Flormar', icon: 'mdi-palette-outline' },
}

const currentBrand = computed(() =>
  (catalogStore.brands || []).find((b) => b.slug.toLowerCase() === brandSlug.value.toLowerCase())
)
const brandName = computed(
  () => currentBrand.value?.name || brandMap[brandSlug.value.toLowerCase()]?.name || brandSlug.value.toUpperCase()
)
const brandIcon = computed(() => brandMap[brandSlug.value.toLowerCase()]?.icon || 'mdi-tag')

const { refreshSeo } = usePageSeo(() => ({
  title: currentBrand.value?.seo_title || `${brandName.value} | رَوْنَق`,
  description:
    currentBrand.value?.seo_description ||
    currentBrand.value?.description ||
    `اكتشف منتجات ${brandName.value} الأصلية وقارن أفضل العروض والأسعار عبر المتاجر الشريكة.`,
  canonical: currentBrand.value?.canonical_url || undefined,
  robots: currentBrand.value?.robots_directive || 'index, follow',
}))

const { data: productsData, pending: loading } = await useAsyncData(
  () => `brand-products:${brandSlug.value}`,
  async () => {
    const [, prodRes] = await Promise.allSettled([
      catalogStore.brands.length ? Promise.resolve(catalogStore.brands) : catalogStore.fetchBrands(),
      catalogApi.getProducts({ brand: brandSlug.value }),
      refreshSeo(),
    ])
    if (prodRes.status === 'fulfilled') {
      const raw = prodRes.value.data as Product[] | PaginatedResponse<Product>
      return Array.isArray(raw) ? raw : raw.results || []
    }
    return []
  },
  { watch: [brandSlug] }
)

const products = computed<Product[]>(() => productsData.value || [])

const sortOptions = [
  { title: 'المميزة أولاً', value: 'featured' },
  { title: 'أفضل عرض أولاً', value: 'offer_price_asc' },
  { title: 'أعلى سعر عرض', value: 'offer_price_desc' },
  { title: 'الأعلى تقييماً', value: 'rating' },
]

const availableCategories = computed(() => {
  const cats = new Set<string>()
  products.value.forEach((p) => {
    const catName = p.category_name || (typeof p.category === 'object' && p.category?.name) || ''
    if (catName) cats.add(catName)
  })
  return Array.from(cats)
})

const filteredProducts = computed(() => {
  let list = [...products.value]
  if (selectedCategory.value !== 'all') {
    list = list.filter((p) => {
      const catName = p.category_name || (typeof p.category === 'object' && p.category?.name) || ''
      return catName === selectedCategory.value
    })
  }
  if (sortBy.value === 'offer_price_asc') {
    list.sort((a, b) => Number(a.affiliate_summary?.best_price_sar || Infinity) - Number(b.affiliate_summary?.best_price_sar || Infinity))
  } else if (sortBy.value === 'offer_price_desc') {
    list.sort((a, b) => Number(b.affiliate_summary?.best_price_sar || 0) - Number(a.affiliate_summary?.best_price_sar || 0))
  } else if (sortBy.value === 'rating') {
    list.sort((a, b) => Number(b.rating_cache || 0) - Number(a.rating_cache || 0))
  }
  return list
})
</script>

<template>
  <div class="site-container py-6 brand-store-page">
    <div class="text-caption text-grey-darken-1 mb-4 d-flex align-center ga-1">
      <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</NuxtLink>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">العلامات التجارية</span>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-jarir-red font-weight-bold">{{ brandName }}</span>
    </div>

    <div class="brand-hero jarir-card overflow-hidden mb-6 bg-white">
      <div class="brand-banner-area bg-plum pa-6 text-white d-flex flex-column flex-md-row justify-space-between align-md-center ga-4">
        <div class="d-flex align-center ga-4">
          <div class="brand-logo-circle bg-white pa-2 rounded-xs shadow-sm flex-shrink-0">
            <img v-if="currentBrand?.logo" :src="currentBrand.logo" :alt="brandName" style="width: 100%; height: 100%; object-fit: contain;" />
            <v-icon v-else size="42" color="#9E1F63">{{ brandIcon }}</v-icon>
          </div>
          <div>
            <div class="d-flex align-center ga-2 flex-wrap">
              <h1 class="brand-title font-weight-black text-h5 mb-0">{{ brandName }}</h1>
              <span class="verified-store-badge">
                <v-icon size="14" color="#2E7D32">mdi-check-decagram</v-icon>
                علامة معتمدة
              </span>
            </div>
            <p class="brand-desc text-caption mt-1 mb-0" style="color: #F4ECE9;">
              {{ currentBrand?.description || `اكتشف منتجات ${brandName} الأصلية وقارن أفضل العروض والأسعار عبر المتاجر الشريكة في السعودية والخليج.` }}
            </p>
          </div>
        </div>

        <div class="brand-stats d-flex ga-4 text-center">
          <div class="stat-box bg-white-10 pa-2 rounded-xs">
            <div class="font-weight-black text-body-1 text-white">{{ products.length }}</div>
            <div class="text-caption" style="color: #F4ECE9;">منتج متاح</div>
          </div>
          <div class="stat-box bg-white-10 pa-2 rounded-xs">
            <div class="font-weight-black text-body-1 text-white">100%</div>
            <div class="text-caption" style="color: #F4ECE9;">أصلي معتمد</div>
          </div>
        </div>
      </div>

      <div class="brand-pills-bar px-4 py-3 bg-grey-lighten-5 border-t d-flex align-center ga-2 overflow-x-auto">
        <span class="text-caption font-weight-bold text-grey-darken-2">الأقسام:</span>
        <button type="button" class="category-pill" :class="{ active: selectedCategory === 'all' }" @click="selectedCategory = 'all'">
          كل منتجات {{ brandName }}
        </button>
        <button v-for="cat in availableCategories" :key="cat" type="button" class="category-pill" :class="{ active: selectedCategory === cat }" @click="selectedCategory = cat">
          {{ cat }}
        </button>
      </div>
    </div>

    <div class="products-header d-flex justify-space-between align-center mb-4">
      <div class="text-body-2 font-weight-bold text-navy">عرض ({{ filteredProducts.length }}) منتج</div>
      <div class="d-flex align-center ga-3">
        <v-select v-model="sortBy" :items="sortOptions" item-title="title" item-value="value" density="compact" variant="outlined" hide-details style="width: 170px;" />
      </div>
    </div>

    <div v-if="loading && !products.length" class="products-grid">
      <div v-for="n in 8" :key="n" class="jarir-card pa-4">
        <v-skeleton-loader type="image, article, button" />
      </div>
    </div>

    <div v-else-if="filteredProducts.length === 0" class="jarir-card py-12 text-center bg-white">
      <v-icon size="54" color="#8A7060" class="mb-3">mdi-package-variant</v-icon>
      <h2 class="text-h6 font-weight-bold mb-2 text-navy">لا توجد منتجات مطابقة حالياً</h2>
      <p class="text-grey mb-4 text-caption">جرّب تغيير فلاتر التصفية أو تصفح الأقسام الأخرى</p>
      <v-btn color="#181818" class="text-white" @click="selectedCategory = 'all'">إعادة تعيين</v-btn>
    </div>

    <div v-else class="products-grid">
      <ProductCard v-for="product in filteredProducts" :key="product.id" :product="product" />
    </div>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
.bg-plum { background: linear-gradient(135deg, #181818 0%, #521336 100%); }
.bg-white-10 { background: rgba(255, 255, 255, 0.14); }
.text-jarir-red { color: var(--midad-primary); }
.brand-hero { border: 1px solid var(--jarir-border); }
.brand-logo-circle { width: 68px; height: 68px; display: flex; align-items: center; justify-content: center; border: 1px solid var(--jarir-border); border-radius: 8px; }
.verified-store-badge { background: #f1fdf4; color: #2E7D32; font-size: 0.74rem; font-weight: 700; padding: 3px 8px; border-radius: 12px; display: inline-flex; align-items: center; gap: 4px; }
.category-pill { background: #ffffff; border: 1px solid var(--jarir-border); border-radius: 20px; padding: 4px 14px; font-size: 0.8rem; font-weight: 600; color: var(--midad-text-secondary); cursor: pointer; white-space: nowrap; transition: all 0.15s ease; }
.category-pill:hover, .category-pill.active { background: var(--midad-primary); color: #ffffff; border-color: var(--midad-primary); }
.products-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
@media (min-width: 768px) { .products-grid { grid-template-columns: repeat(3, 1fr); } }
@media (min-width: 1024px) { .products-grid { grid-template-columns: repeat(4, 1fr); } }
</style>
