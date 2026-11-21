<template>
  <div class="jarir-home">
    <div class="site-container home-content py-4">
      <!-- 1. Category Shortcuts Row -->
      <section class="category-shortcuts mb-6" aria-label="تصفح الفئات">
        <router-link
          v-for="category in categories"
          :key="category.slug"
          :to="`/category/${category.slug}`"
          class="shortcut"
        >
          <span class="shortcut-image">
            <img
              v-if="getCategoryImage(category)"
              :src="getCategoryImage(category)"
              :alt="category.name"
              loading="lazy"
              @error="markCategoryImageFailed(category.slug)"
            />
            <v-icon v-else size="30" color="primary">{{ getCategoryFallbackIcon(category) }}</v-icon>
          </span>
          <span class="shortcut-name">{{ category.name }}</span>
        </router-link>
      </section>

      <!-- 2. Hero Banners Carousel -->
      <section v-if="heroSlides.length > 0" class="hero-carousel mb-8" aria-label="عروض المتجر">
        <router-link :to="activeSlide.link || '/category/all'" class="hero-image-link">
          <img :src="activeSlide.image" :alt="activeSlide.alt || 'عروض المتجر'" />
        </router-link>
        <button class="hero-arrow hero-arrow--next" type="button" aria-label="العرض التالي" @click="nextSlide">
          <v-icon>mdi-chevron-right</v-icon>
        </button>
        <button class="hero-arrow hero-arrow--previous" type="button" aria-label="العرض السابق" @click="previousSlide">
          <v-icon>mdi-chevron-left</v-icon>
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

      <!-- 3. Flash Deals with Live Countdown -->
      <section v-if="flashDealProducts.length > 0" class="flash-deals-block jarir-card pa-4 mb-8 bg-white border-2 border-red">
        <ProductCarousel
          title="عروض الفلاش الحصرية"
          :products="flashDealProducts"
          view-all-url="/category/all?collection=flash"
          :countdown="countdownText"
        />
      </section>

      <!-- 4. Official Brand Flagship Stores -->
      <section class="home-section brand-section mb-8">
        <div class="section-heading d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <div class="d-flex align-center gap-2">
            <v-icon color="#0096C7">mdi-store-check-outline</v-icon>
            <h2 class="text-h6 font-weight-black text-navy mb-0">المتاجر الرسمية للعلامات التجارية</h2>
          </div>
          <router-link to="/category/all" class="text-caption font-weight-bold text-jarir-red text-decoration-none">
            جميع الماركات
            <v-icon size="14">mdi-chevron-left</v-icon>
          </router-link>
        </div>
        <div class="brand-row">
          <router-link
            v-for="brand in officialBrands"
            :key="brand.slug"
            :to="`/brand/${brand.slug}`"
            class="brand-mark jarir-card pa-3 text-center text-decoration-none bg-white"
          >
            <img :src="brand.logo || brand.image || '/assets/placeholder-product.svg'" :alt="brand.name" loading="lazy" class="brand-img" />
            <div class="brand-label text-caption font-weight-bold text-navy mt-2">{{ brand.name }}</div>
          </router-link>
        </div>
      </section>

      <!-- 5. Best Sellers Carousel -->
      <ProductCarousel
        v-if="bestSellerProducts.length > 0"
        title="الأكثر مبيعاً في مداد"
        :products="bestSellerProducts"
        view-all-url="/category/all?sort=bestseller"
      />

      <!-- 6. Explore Top Picks Tiles Grid -->
      <section class="home-section picks-section mb-8">
        <div class="section-heading d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <h2 class="text-h6 font-weight-black text-navy mb-0">اكتشف أفضل اختياراتنا</h2>
        </div>
        <div class="picks-grid">
          <router-link
            v-for="category in pickCategories"
            :key="category.slug"
            :to="`/category/${category.slug}`"
            class="pick-tile jarir-card overflow-hidden text-decoration-none"
          >
            <img
              v-if="getCategoryImage(category)"
              :src="getCategoryImage(category)"
              :alt="category.name"
              loading="lazy"
              @error="markCategoryImageFailed(category.slug)"
            />
            <div v-else class="d-flex align-center justify-center bg-grey-lighten-4" style="height: 120px;">
              <v-icon size="44" color="primary">{{ getCategoryFallbackIcon(category) }}</v-icon>
            </div>
            <span class="pick-title font-weight-bold">{{ category.name }}</span>
          </router-link>
        </div>
      </section>

      <!-- 7. Value Proposition -->
      <section class="why-jarir jarir-card pa-6 mb-8 bg-white">
        <h2 class="text-h6 font-weight-black text-navy text-center mb-6">لماذا تتسوق من {{ storeName }}؟</h2>
        <div class="why-grid">
          <router-link to="/track" class="why-item text-decoration-none text-navy">
            <v-icon size="36" color="#D4070E">mdi-truck-fast-outline</v-icon>
            <div class="font-weight-bold mt-2">شحن وتوصيل سريع</div>
            <div class="text-caption text-grey">توصيل موثوق لباب منزلك مع تتبع مباشر للطلب</div>
          </router-link>

          <router-link to="/warranty" class="why-item text-decoration-none text-navy">
            <v-icon size="36" color="#2563eb">mdi-shield-check</v-icon>
            <div class="font-weight-bold mt-2">ضمان {{ storeName }} سنتين</div>
            <div class="text-caption text-grey">ضمان معتمد وصيانة فورية للأجهزة والإلكترونيات</div>
          </router-link>

          <router-link to="/installments" class="why-item text-decoration-none text-navy">
            <v-icon size="36" color="#059669">mdi-credit-card-outline</v-icon>
            <div class="font-weight-bold mt-2">تقسيط 0% فوائد</div>
            <div class="text-caption text-grey">مع تمارا، تابي، وبطاقات الائتمان البنكية المعتمدة</div>
          </router-link>

          <router-link to="/customer-care" class="why-item text-decoration-none text-navy">
            <v-icon size="36" color="#d97706">mdi-sync</v-icon>
            <div class="font-weight-bold mt-2">خدمة الاستبدال Trade-In</div>
            <div class="text-caption text-grey">قيّم جهازك القديم واستبدله بقسيمة شراء فورية</div>
          </router-link>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import ProductCarousel from '@/components/catalog/ProductCarousel.vue'
import { useCatalogStore } from '@/stores/catalog'

const catalogStore = useCatalogStore()

// Dynamic data fetched from Django Backend API
const categories = computed(() => catalogStore.categories || [])
const storeName = computed(() => catalogStore.storeSettings?.store_name || 'مِداد')
const failedCategoryImages = ref(new Set())

const CATEGORY_FALLBACK_ICONS = {
  'coffee-and-honey': 'mdi-coffee-outline',
  'spices-and-nuts': 'mdi-seed-outline',
  'silver-and-agate': 'mdi-diamond-stone',
  'traditional-wear': 'mdi-tshirt-crew-outline',
  'digital-cards': 'mdi-credit-card-chip-outline',
  books: 'mdi-book-open-page-variant-outline',
  phones: 'mdi-cellphone',
  computers: 'mdi-laptop',
  televisions: 'mdi-television',
  games: 'mdi-gamepad-variant-outline',
  office: 'mdi-briefcase-outline',
  school: 'mdi-school-outline',
  toys: 'mdi-toy-brick-outline',
  arts: 'mdi-palette-outline',
  travel: 'mdi-bag-suitcase-outline',
  music: 'mdi-music',
}

function getCategoryImage(category) {
  if (!category || failedCategoryImages.value.has(category.slug)) return ''
  return category.image || category.icon || ''
}

function markCategoryImageFailed(slug) {
  if (!slug) return
  const next = new Set(failedCategoryImages.value)
  next.add(slug)
  failedCategoryImages.value = next
}

function getCategoryFallbackIcon(category) {
  if (category?.icon_name) return category.icon_name
  return CATEGORY_FALLBACK_ICONS[category?.slug] || 'mdi-shape-outline'
}

const heroSlides = computed(() => {
  const banners = catalogStore.heroBanners || []
  if (!banners.length) return []
  return banners.map((b) => ({
    image: b.image_desktop || b.image_mobile || b.image || '',
    alt: b.title || 'عروض مكتبة مداد',
    link: b.link_url || '/category/all',
  }))
})

// Official Brands list from Backend
const isYemenMode = computed(() => catalogStore.storeSettings?.operating_country === 'YE')
const officialBrands = computed(() => catalogStore.brands || [])

// Top Picks derived dynamically from featured backend categories
const pickCategories = computed(() => {
  const cats = catalogStore.categories || []
  return cats.filter((c) => c.is_featured).slice(0, 6)
})

// Slide logic
const activeSlideIndex = ref(0)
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
let countdownTimer = null

// Countdown timer for Flash Deals (14 hours, 28 mins)
const secondsRemaining = ref(14 * 3600 + 28 * 60 + 45)
const countdownText = computed(() => {
  const h = Math.floor(secondsRemaining.value / 3600)
  const m = Math.floor((secondsRemaining.value % 3600) / 60)
  const s = secondsRemaining.value % 60
  return `${h.toString().padStart(2, '0')}:${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`
})

// Products mapped from catalog store
const flashDealProducts = computed(() => {
  return (catalogStore.products || []).filter((p) => p.compare_at_price || p.is_featured).slice(0, 8)
})

const bestSellerProducts = computed(() => {
  return (catalogStore.products || []).slice(0, 8)
})

onMounted(async () => {
  slideTimer = setInterval(nextSlide, 5000)
  countdownTimer = setInterval(() => {
    if (secondsRemaining.value > 0) secondsRemaining.value--
  }, 1000)

  await Promise.allSettled([
    catalogStore.fetchCategories(),
    catalogStore.fetchHeroBanners(),
    catalogStore.fetchBrands({ featured: 1 }),
    catalogStore.fetchProducts({ page_size: 24 }),
  ])
})

onUnmounted(() => {
  clearInterval(slideTimer)
  clearInterval(countdownTimer)
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}
.border-red {
  border: 1px solid #fee2e2 !important;
}

.category-shortcuts {
  display: flex;
  gap: 12px;
  overflow-x: auto;
  padding-bottom: 6px;
  scrollbar-width: thin;
}

.shortcut {
  flex: 0 0 100px;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-decoration: none;
  color: #1A2330;
  text-align: center;
}

.shortcut-image {
  width: 72px;
  height: 72px;
  border-radius: 50%;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 6px;
  overflow: hidden;
  transition: transform 0.15s ease, border-color 0.15s ease;
}

.shortcut:hover .shortcut-image {
  transform: translateY(-2px);
  border-color: #D4070E;
}

.shortcut-image img {
  width: 60px;
  height: 60px;
  object-fit: contain;
}

.shortcut-name {
  font-size: 0.78rem;
  font-weight: 700;
  line-height: 1.2;
}

.hero-carousel {
  position: relative;
  border-radius: 4px;
  overflow: hidden;
  border: 1px solid #e5e7eb;
}

.hero-image-link img {
  width: 100%;
  height: auto;
  display: block;
}

.hero-arrow {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid #e5e7eb;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #1A2330;
  transition: background 0.15s ease;
}
.hero-arrow:hover {
  background: #ffffff;
}
.hero-arrow--next {
  right: 12px;
}
.hero-arrow--previous {
  left: 12px;
}

.hero-dots {
  position: absolute;
  bottom: 12px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 8px;
}

.hero-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: none;
  background: rgba(255, 255, 255, 0.6);
  cursor: pointer;
  transition: all 0.15s ease;
}
.hero-dot--active {
  background: #D4070E;
  width: 24px;
  border-radius: 10px;
}

.brand-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
@media (min-width: 768px) {
  .brand-row {
    grid-template-columns: repeat(6, 1fr);
  }
}

.brand-mark {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: border-color 0.15s ease, transform 0.15s ease;
}
.brand-mark:hover {
  border-color: #0096C7;
  transform: translateY(-2px);
}

.brand-img {
  height: 38px;
  max-width: 90px;
  object-fit: contain;
}

.picks-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (min-width: 768px) {
  .picks-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.pick-tile {
  background: #ffffff;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 16px;
  transition: transform 0.15s ease, border-color 0.15s ease;
}
.pick-tile:hover {
  transform: translateY(-2px);
  border-color: #0096C7;
}
.pick-tile img {
  width: 100%;
  height: 140px;
  object-fit: contain;
  margin-bottom: 8px;
}
.pick-title {
  color: #1A2330;
  font-size: 0.9rem;
}

.why-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 20px;
  text-align: center;
}
@media (min-width: 768px) {
  .why-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.why-item {
  padding: 12px;
  transition: transform 0.15s ease;
}
.why-item:hover {
  transform: translateY(-2px);
}
</style>
