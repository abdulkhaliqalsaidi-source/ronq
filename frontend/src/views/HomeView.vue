<script setup>
import { computed, onMounted, onUnmounted, ref, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { catalogApi } from '@/api'
import ProductCarousel from '@/components/catalog/ProductCarousel.vue'
import CategoryCircleStrip from '@/components/home/CategoryCircleStrip.vue'
import { useCatalogStore } from '@/stores/catalog'
import { usePageSeo } from '@/composables/usePageSeo'

usePageSeo()

const { locale, t } = useI18n()
const catalogStore = useCatalogStore()
const isArabic = computed(() => locale.value === 'ar')

const categories = computed(() => (catalogStore.categories || []).filter((c) => !c.parent))
const storeName = computed(() => catalogStore.storeSettings?.store_name || 'رَوْنَق')
const displayStoreName = computed(() => (isArabic.value ? storeName.value : t('brand.name')))

function brandLabel(brand) {
  if (!isArabic.value && brand?.name_en) return brand.name_en
  return brand?.name || ''
}

const heroSlides = computed(() => {
  const banners = catalogStore.heroBanners || []
  if (!banners.length) return []
  return banners.map((b) => ({
    image: b.image_desktop || b.image_mobile || b.image || '',
    alt: b.title || 'عروض رَوْنَق للجمال والأزياء',
    link: b.link_url || '/category/all',
  }))
})

const promoTopBanners = computed(() =>
  (catalogStore.promoBanners || []).filter((p) => p.position === 'home_top').slice(0, 4)
)
const promoMiddleBanners = computed(() =>
  (catalogStore.promoBanners || []).filter((p) => p.position === 'home_middle').slice(0, 2)
)
const promoBottomBanners = computed(() =>
  (catalogStore.promoBanners || []).filter((p) => p.position === 'home_bottom').slice(0, 4)
)

const officialBrands = computed(() => (catalogStore.brands || []).slice(0, 12))

const flashDealProducts = ref([])
const bestSellerProducts = ref([])
const newArrivalProducts = ref([])
const skincareProducts = ref([])
const makeupProducts = ref([])
const perfumesProducts = ref([])
const supplementsFashionProducts = ref([])
const homeDataLoaded = shallowRef(false)

const hasHomepageOffers = computed(() => [
  flashDealProducts.value,
  bestSellerProducts.value,
  newArrivalProducts.value,
  skincareProducts.value,
  makeupProducts.value,
  perfumesProducts.value,
  supplementsFashionProducts.value,
].some((products) => products.length > 0))

const activeSlideIndex = shallowRef(0)
const activeSlide = computed(() => heroSlides.value[activeSlideIndex.value] || heroSlides.value[0] || {})

function nextSlide() {
  if (heroSlides.value.length <= 1) return
  activeSlideIndex.value = (activeSlideIndex.value + 1) % heroSlides.value.length
}
function previousSlide() {
  if (heroSlides.value.length <= 1) return
  activeSlideIndex.value = (activeSlideIndex.value - 1 + heroSlides.value.length) % heroSlides.value.length
}

let slideTimer = null

async function fetchHomeShelves() {
  const [featuredRes, newRes, bestRes, skincareRes, makeupRes, perfumesRes, supplementsRes, fashionRes] = await Promise.allSettled([
    catalogApi.getProducts({ is_featured: 1, page_size: 8 }),
    catalogApi.getProducts({ ordering: '-created_at', page_size: 8 }),
    catalogApi.getProducts({ is_best_seller: 1, page_size: 8 }),
    catalogApi.getProducts({ category: 'skincare', page_size: 8 }),
    catalogApi.getProducts({ category: 'makeup', page_size: 8 }),
    catalogApi.getProducts({ category: 'perfumes', page_size: 8 }),
    catalogApi.getProducts({ category: 'supplements', page_size: 6 }),
    catalogApi.getProducts({ category: 'fashion', page_size: 6 }),
  ])

  const unwrap = (res) => (res.status === 'fulfilled' ? (res.value.data?.results ?? res.value.data ?? []) : [])
  const withCurrentOffers = (products) => products.filter((product) => Number(product.affiliate_summary?.offer_count || 0) > 0)

  flashDealProducts.value = withCurrentOffers(unwrap(featuredRes))
  newArrivalProducts.value = withCurrentOffers(unwrap(newRes))
  bestSellerProducts.value = withCurrentOffers(unwrap(bestRes))
  skincareProducts.value = withCurrentOffers(unwrap(skincareRes))
  makeupProducts.value = withCurrentOffers(unwrap(makeupRes))
  perfumesProducts.value = withCurrentOffers(unwrap(perfumesRes))
  const combinedSuppFashion = [...unwrap(supplementsRes), ...unwrap(fashionRes)]
  supplementsFashionProducts.value = withCurrentOffers(combinedSuppFashion).slice(0, 8)
}

onMounted(async () => {
  slideTimer = window.setInterval(nextSlide, 5000)

  await Promise.allSettled([
    catalogStore.fetchCategories(),
    catalogStore.fetchHeroBanners(),
    catalogStore.fetchPromoBanners(),
    catalogStore.fetchBrands({ featured: 1 }),
    catalogStore.fetchProducts({ page_size: 24 }),
    fetchHomeShelves(),
  ])
  homeDataLoaded.value = true
})

onUnmounted(() => {
  if (slideTimer !== null) clearInterval(slideTimer)
})
</script>

<template>
  <div class="nice-home">
    <h1 class="sr-only">{{ $t('home.pageTitle') }}</h1>

    <div class="site-container home-content py-4">
      <!-- 1. Editorial Hero Carousel -->
      <section v-if="heroSlides.length > 0" class="hero-carousel mb-6" :aria-label="$t('nav.storeDeals')">
        <router-link
          :to="activeSlide.link || '/category/all'"
          :aria-label="activeSlide.alt || $t('nav.storeDeals')"
          class="hero-image-link"
        >
          <img :src="activeSlide.image" :alt="activeSlide.alt || $t('nav.storeDeals')" />
        </router-link>

        <button
          class="hero-arrow hero-arrow--start"
          type="button"
          :aria-label="isArabic ? 'العرض السابق' : 'Previous slide'"
          @click="previousSlide"
        >
          <v-icon size="20">{{ isArabic ? 'mdi-chevron-right' : 'mdi-chevron-left' }}</v-icon>
        </button>

        <button
          class="hero-arrow hero-arrow--end"
          type="button"
          :aria-label="isArabic ? 'العرض التالي' : 'Next slide'"
          @click="nextSlide"
        >
          <v-icon size="20">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        </button>

        <div class="hero-dots" aria-label="اختيار العرض">
          <button
            v-for="(slide, index) in heroSlides"
            :key="slide.image"
            :class="['hero-dot', { 'hero-dot--active': index === activeSlideIndex }]"
            type="button"
            :aria-label="`العرض ${index + 1}`"
            :aria-current="index === activeSlideIndex ? 'true' : undefined"
            @click="activeSlideIndex = index"
          />
        </div>
      </section>

      <!-- 2. Circular Story Category Strip -->
      <CategoryCircleStrip v-if="categories.length > 0" :categories="categories" :is-arabic="isArabic" />

      <!-- Empty State if no active partner offers -->
      <section v-if="homeDataLoaded && !hasHomepageOffers" class="jarir-card pa-8 mb-8 text-center">
        <v-icon size="40" color="#9E1F63" class="mb-2">mdi-store-search-outline</v-icon>
        <h2 class="text-subtitle-1 font-weight-black mb-2">{{ $t('home.noPartnerOffersTitle') }}</h2>
        <p class="text-body-2 text-grey-darken-1 mb-4">{{ $t('home.noPartnerOffersBody') }}</p>
        <router-link to="/category/all" class="text-jarir-red font-weight-bold text-decoration-none">
          {{ $t('home.catalogPill') }}
        </router-link>
      </section>

      <!-- 3. Flash Deals Carousel Band with Countdown -->
      <section v-if="flashDealProducts.length > 0" class="flash-deals-band mb-8">
        <ProductCarousel
          class="my-0"
          :title="$t('home.flashDeals')"
          :products="flashDealProducts"
          :show-countdown="true"
          view-all-url="/category/all?collection=weekly-deals"
        />
      </section>

      <!-- 4. Top 4-Column Promo Banners -->
      <section v-if="promoTopBanners.length > 0" class="promo-grid-4 mb-8" :aria-label="$t('home.spotlightsTitle')">
        <router-link
          v-for="banner in promoTopBanners"
          :key="banner.id"
          :to="banner.link_url || '/category/all'"
          :aria-label="banner.title"
          class="promo-tile"
        >
          <img :src="banner.image" :alt="banner.title" loading="lazy" />
        </router-link>
      </section>

      <!-- 5. Official Beauty Brands Showcase -->
      <section v-if="officialBrands.length > 0" class="brand-section mb-8">
        <div class="section-top d-flex justify-space-between align-center mb-4">
          <h2 class="section-heading-text">{{ $t('home.featuredBrands') }}</h2>
          <router-link to="/category/all" class="brand-more-link">
            <span>{{ $t('home.allBrands') }}</span>
            <v-icon size="15">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
          </router-link>
        </div>

        <div class="brand-strip">
          <router-link
            v-for="brand in officialBrands"
            :key="brand.slug"
            :to="`/brand/${brand.slug}`"
            class="brand-tile"
          >
            <img :src="brand.logo || brand.image || '/placeholder-product.svg'" :alt="brandLabel(brand)" loading="lazy" class="brand-img" />
            <span class="brand-label">{{ brandLabel(brand) }}</span>
          </router-link>
        </div>
      </section>

      <!-- 6. Best Sellers & New Arrivals Carousels -->
      <ProductCarousel
        v-if="bestSellerProducts.length > 0"
        :title="$t('home.bestSellers')"
        :products="bestSellerProducts"
        view-all-url="/category/all?collection=best-sellers"
      />

      <ProductCarousel
        v-if="newArrivalProducts.length > 0"
        :title="$t('home.newArrivals')"
        :products="newArrivalProducts"
        view-all-url="/category/all"
      />

      <!-- 7. Middle Dual Spotlight Banners -->
      <section v-if="promoMiddleBanners.length > 0" class="promo-grid-2 my-8" :aria-label="$t('nav.storeDeals')">
        <router-link
          v-for="banner in promoMiddleBanners"
          :key="banner.id"
          :to="banner.link_url || '/category/all'"
          :aria-label="banner.title"
          class="promo-wide-tile"
        >
          <img :src="banner.image" :alt="banner.title" loading="lazy" />
        </router-link>
      </section>

      <!-- 8. Department Shelves -->
      <ProductCarousel
        v-if="skincareProducts.length > 0"
        :title="$t('home.skincareSection')"
        :products="skincareProducts"
        view-all-url="/category/skincare"
      />

      <ProductCarousel
        v-if="makeupProducts.length > 0"
        :title="$t('home.makeupSection')"
        :products="makeupProducts"
        view-all-url="/category/makeup"
      />

      <!-- 9. Bottom 4-Column Lifestyle Spotlights -->
      <section v-if="promoBottomBanners.length > 0" class="promo-grid-4 my-8" :aria-label="$t('home.spotlightsTitle')">
        <router-link
          v-for="banner in promoBottomBanners"
          :key="banner.id"
          :to="banner.link_url || '/category/all'"
          :aria-label="banner.title"
          class="promo-tile"
        >
          <img :src="banner.image" :alt="banner.title" loading="lazy" />
        </router-link>
      </section>

      <ProductCarousel
        v-if="perfumesProducts.length > 0"
        :title="$t('home.perfumesSection')"
        :products="perfumesProducts"
        view-all-url="/category/perfumes"
      />

      <ProductCarousel
        v-if="supplementsFashionProducts.length > 0"
        :title="$t('home.supplementsFashionSection')"
        :products="supplementsFashionProducts"
        view-all-url="/category/supplements"
      />

      <!-- 10. Affiliate Guide Strip -->
      <section class="affiliate-guide-card pa-6 my-8">
        <h2 class="text-h6 font-weight-black text-center mb-6" style="color: #181818;">
          {{ $t('home.affiliateGuideTitle', { name: displayStoreName }) }}
        </h2>
        <div class="why-grid">
          <router-link to="/compare" class="why-item">
            <span class="why-icon"><v-icon size="24" color="#9E1F63">mdi-scale-balance</v-icon></span>
            <div class="why-title">{{ $t('home.affiliateCompareTitle') }}</div>
            <div class="why-desc">{{ $t('home.affiliateCompareDesc') }}</div>
          </router-link>

          <router-link to="/affiliate-disclosure" class="why-item">
            <span class="why-icon"><v-icon size="24" color="#9E1F63">mdi-link-variant</v-icon></span>
            <div class="why-title">{{ $t('home.affiliateTransparencyTitle') }}</div>
            <div class="why-desc">{{ $t('home.affiliateTransparencyDesc') }}</div>
          </router-link>

          <router-link to="/category/all" class="why-item">
            <span class="why-icon"><v-icon size="24" color="#181818">mdi-store-search-outline</v-icon></span>
            <div class="why-title">{{ $t('home.partnerCheckoutTitle') }}</div>
            <div class="why-desc">{{ $t('home.partnerCheckoutDesc') }}</div>
          </router-link>

          <router-link to="/affiliate-disclosure" class="why-item">
            <span class="why-icon"><v-icon size="24" color="#0E8A47">mdi-shield-check-outline</v-icon></span>
            <div class="why-title">{{ $t('home.partnerCareTitle') }}</div>
            <div class="why-desc">{{ $t('home.partnerCareDesc') }}</div>
          </router-link>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.nice-home {
  background: #FFFFFF;
}

.hero-carousel {
  position: relative;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid var(--jarir-border);
  background: #F7F7F7;
}

.hero-image-link {
  display: block;
}

.hero-image-link img {
  width: 100%;
  max-height: 400px;
  height: auto;
  object-fit: cover;
  display: block;
}

.hero-arrow {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid #EAEAEA;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #181818;
  transition: all 0.18s ease;
}

.hero-arrow:hover {
  background: #181818;
  color: #FFFFFF;
  border-color: #181818;
}

.hero-arrow--start {
  inset-inline-start: 14px;
}

.hero-arrow--end {
  inset-inline-end: 14px;
}

.hero-dots {
  position: absolute;
  bottom: 12px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 6px;
  background: rgba(24, 24, 24, 0.45);
  padding: 5px 10px;
  border-radius: 999px;
}

.hero-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.65);
  cursor: pointer;
  transition: all 0.18s ease;
}

.hero-dot--active {
  background: #D81B60;
  width: 22px;
  border-radius: 999px;
}

.flash-deals-band {
  background: linear-gradient(180deg, #FDF2F6 0%, #FFFFFF 100%);
  border: 1px solid #F4DCE6;
  border-radius: 16px;
  padding: 18px 18px 14px;
}

.promo-grid-4 {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

@media (min-width: 768px) {
  .promo-grid-4 {
    grid-template-columns: repeat(4, 1fr);
    gap: 16px;
  }
}

.promo-grid-2 {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 768px) {
  .promo-grid-2 {
    grid-template-columns: repeat(2, 1fr);
    gap: 16px;
  }
}

.promo-tile,
.promo-wide-tile {
  display: block;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid var(--jarir-border);
  transition: transform 0.18s ease, box-shadow 0.18s ease;
}

.promo-tile:hover,
.promo-wide-tile:hover {
  transform: translateY(-2px);
  box-shadow: var(--jarir-shadow-md);
}

.promo-tile img,
.promo-wide-tile img {
  width: 100%;
  height: auto;
  display: block;
}

.section-heading-text {
  font-size: 1.25rem;
  font-weight: 900;
  color: var(--midad-obsidian);
  margin: 0;
  position: relative;
  padding-inline-start: 12px;
}

.section-heading-text::before {
  content: '';
  position: absolute;
  inset-inline-start: 0;
  top: 4px;
  bottom: 4px;
  width: 4px;
  border-radius: 4px;
  background: var(--midad-primary);
}

.brand-more-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: 0.82rem;
  font-weight: 800;
  color: var(--midad-primary);
  text-decoration: none;
}

.brand-strip {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

@media (min-width: 768px) {
  .brand-strip {
    grid-template-columns: repeat(6, 1fr);
  }
}

.brand-tile {
  background: #F7F7F7;
  border: 1px solid var(--jarir-border);
  border-radius: 14px;
  padding: 14px 10px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 92px;
  text-decoration: none;
  color: var(--midad-obsidian);
  transition: all 0.18s ease;
}

.brand-tile:hover {
  background: #FFFFFF;
  border-color: var(--midad-primary);
  box-shadow: var(--jarir-shadow-sm);
  transform: translateY(-2px);
}

.brand-img {
  height: 38px;
  max-width: 96px;
  object-fit: contain;
}

.brand-label {
  font-size: 0.76rem;
  font-weight: 700;
  margin-top: 8px;
  text-align: center;
}

.affiliate-guide-card {
  background: #FAFAFA;
  border: 1px solid var(--jarir-border);
  border-radius: 16px;
}

.why-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 18px;
}

@media (min-width: 900px) {
  .why-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.why-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  text-decoration: none;
  padding: 10px;
  border-radius: 12px;
  transition: background 0.15s ease;
}

.why-item:hover {
  background: #FFFFFF;
}

.why-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #FFFFFF;
  border: 1px solid var(--jarir-border);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 10px;
}

.why-title {
  font-size: 0.86rem;
  font-weight: 800;
  color: var(--midad-obsidian);
  margin-bottom: 4px;
}

.why-desc {
  font-size: 0.75rem;
  color: var(--midad-text-secondary);
  line-height: 1.5;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
}

@media (max-width: 640px) {
  .flash-deals-band {
    padding: 14px 12px 10px;
  }
}
</style>
