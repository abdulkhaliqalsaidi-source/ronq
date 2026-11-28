<template>
  <main class="site-container jarir-category-page py-6">
    <!-- Breadcrumb -->
    <nav class="breadcrumbs d-flex align-center gap-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">{{ pageTitle }}</span>
    </nav>

    <!-- Category Header -->
    <div class="category-header d-flex flex-column flex-sm-row justify-space-between align-sm-center gap-3 pb-4 mb-6 border-b">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">{{ pageTitle }}</h1>
        <p v-if="category?.description" class="text-body-2 text-grey-darken-1 mb-1">
          {{ category.description }}
        </p>
        <p class="text-caption text-grey-darken-1 mb-0" v-if="listing.totalCount.value">
          عرض {{ listing.totalCount.value.toLocaleString('ar-SA') }} منتج
        </p>
      </div>

      <!-- Quick category links if on 'all' -->
      <nav class="category-pills-row d-flex gap-2 overflow-x-auto" aria-label="الأقسام" v-if="categorySlug === 'all'">
        <router-link
          v-for="item in rootCategories"
          :key="item.slug"
          :to="`/category/${item.slug}`"
          class="cat-pill text-caption text-decoration-none"
        >
          {{ categoryLabel(item) }}
        </router-link>
      </nav>
    </div>

    <!-- Main 2-Column Catalog Layout -->
    <div class="catalog-layout">
      <!-- Desktop Sidebar -->
      <div class="d-none d-md-block sidebar-col">
        <FacetSidebar
          :categories="facetCategories"
          :current-category="categorySlug"
          :brands="facetBrands"
          :selected-brand="listingBrand"
          @update:selected-brand="(val) => onBrandChange(val)"
          @select-category="(slug) => $router.push(`/category/${slug}`)"
          @reset="resetFilters"
        />
      </div>

      <!-- Main Products Content Area -->
      <div class="content-col flex-1">
        <!-- Control Bar: Search, Mobile filter trigger, Sort -->
        <div class="control-bar jarir-card bg-white pa-3 mb-4 d-flex flex-wrap justify-space-between align-center gap-3">
          <!-- Mobile Filter Trigger Button -->
          <v-btn
            class="d-md-none"
            variant="outlined"
            color="#9E1F63"
            size="small"
            prepend-icon="mdi-tune-variant"
            @click="mobileFilterDrawer = true"
          >
            تصفية النتائج
          </v-btn>

          <!-- Search within category -->
          <div class="inline-search d-flex align-center flex-1 max-w-sm">
            <v-text-field
              v-model="listing.search.value"
              density="compact"
              variant="outlined"
              hide-details
              placeholder="ابحث في هذا القسم..."
              prepend-inner-icon="mdi-magnify"
              clearable
              class="w-100"
            />
          </div>

          <!-- Sort Selector -->
          <div class="d-flex align-center ga-2">
            <span class="text-caption font-weight-bold text-grey-darken-2 d-none d-sm-inline">ترتيب حسب:</span>
            <select
              v-model="listing.ordering.value"
              aria-label="ترتيب المنتجات"
              class="sort-select text-caption font-weight-medium"
            >
              <option value="-created_at">الأحدث</option>
              <option value="-rating_cache">الأعلى تقييماً</option>
              <option value="name">الاسم أبجدياً</option>
            </select>
          </div>
        </div>

        <!-- Error Alert -->
        <v-alert v-if="listing.error.value" type="error" variant="tonal" class="mb-4" closable>
          {{ listing.error.value }}
          <template #append>
            <v-btn variant="text" color="error" @click="listing.refresh">إعادة المحاولة</v-btn>
          </template>
        </v-alert>

        <!-- Loading Skeletons -->
        <div v-if="listing.loading.value && !listing.products.value.length" class="catalog-loading">
          <v-skeleton-loader v-for="index in 8" :key="index" type="card" />
        </div>

        <!-- Products Grid -->
        <ProductGrid v-else-if="listing.products.value.length" :products="listing.products.value" />

        <!-- Empty State -->
        <div v-else-if="!listing.loading.value" class="empty-products jarir-card bg-white pa-8 text-center my-6">
          <v-icon size="48" color="#8A7060" class="mb-3">mdi-package-variant-closed</v-icon>
          <h2 class="text-h6 font-weight-bold text-navy mb-2">لا توجد منتجات مطابقة للبحث أو التصفية</h2>
          <p class="text-body-2 text-grey-darken-1 mb-4">
            جرّب تغيير كلمات البحث أو تخفيف شروط التصفية.
          </p>
          <v-btn color="#181818" variant="flat" size="small" class="font-weight-bold text-white" @click="resetFilters">
            إعادة ضبط خيارات التصفية
          </v-btn>
        </div>

        <!-- Load More Pagination -->
        <div v-if="listing.hasMore.value" class="d-flex justify-center mt-6">
          <v-btn
            color="#181818"
            variant="outlined"
            size="large"
            class="font-weight-bold px-8"
            :loading="listing.loading.value"
            @click="listing.loadMore"
          >
            تحميل المزيد من المنتجات
          </v-btn>
        </div>
      </div>
    </div>

    <!-- Mobile Filter Drawer -->
    <v-bottom-sheet
      v-model="mobileFilterDrawer"
      class="d-lg-none"
    >
      <v-card rounded="t-xl" class="pa-4" style="max-height: 80vh; overflow-y: auto;">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-subtitle-1 font-weight-black text-navy mb-0">تصفية النتائج</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="mobileFilterDrawer = false" />
        </div>
        <FacetSidebar
          :categories="facetCategories"
          :current-category="categorySlug"
          :brands="facetBrands"
          :selected-brand="listingBrand"
          @update:selected-brand="(val) => onBrandChange(val)"
          @select-category="(slug) => { $router.push(`/category/${slug}`); mobileFilterDrawer = false; }"
          @reset="resetFilters"
        />
        <v-btn
          block
          color="#181818"
          class="font-weight-bold mt-4 text-white"
          @click="mobileFilterDrawer = false"
        >
          تطبيق الفلاتر
        </v-btn>
      </v-card>
    </v-bottom-sheet>
  </main>
</template>

<script setup>
import { computed, ref, shallowRef, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import FacetSidebar from '@/components/catalog/FacetSidebar.vue'
import ProductGrid from '@/components/catalog/ProductGrid.vue'
import { useCatalogStore } from '@/stores/catalog'
import { useCatalogListing } from '@/composables/useCatalogListing'
import { catalogApi } from '@/api'
import { usePageSeo } from '@/composables/usePageSeo'

usePageSeo()

const route = useRoute()
const router = useRouter()
const { locale } = useI18n()
const catalogStore = useCatalogStore()
const isArabic = computed(() => locale.value === 'ar')

const categorySlug = computed(() => String(route.params.slug || 'all'))
const collectionSlug = computed(() => String(route.query.collection || ''))
const listingBrand = shallowRef(String(route.query.brand || ''))

const availableCategories = computed(() => catalogStore.categories || [])
const rootCategories = computed(() => availableCategories.value.filter((item) => !item.parent))
const collection = computed(() => (catalogStore.collections || []).find((item) => item.slug === collectionSlug.value))
const category = computed(() => availableCategories.value.find((item) => item.slug === categorySlug.value))
function categoryLabel(cat) {
  if (!isArabic.value && cat?.name_en) return cat.name_en
  return cat?.name || ''
}
const pageTitle = computed(() =>
  (!isArabic.value && collection.value?.name_en ? collection.value.name_en : (collection.value?.name || collection.value?.title)) ||
  (listingBrand.value ? `منتجات ${listingBrand.value.toUpperCase()}` : null) ||
  (category.value ? categoryLabel(category.value) : null) ||
  (categorySlug.value === 'all' ? (isArabic.value ? 'جميع المنتجات' : 'All Products') : 'منتجات رَوْنَق')
)

const listing = useCatalogListing({
  categorySlug,
  collectionSlug,
  brandSlug: listingBrand,
  initialSearch: String(route.query.q || route.query.search || '')
})

const mobileFilterDrawer = shallowRef(false)
const facetBrands = ref([])
const facetCategories = ref([])

watch(() => route.query.q || route.query.search, (value) => {
  listing.search.value = String(value || '')
})

watch(() => route.query.brand, (value) => {
  listingBrand.value = String(value || '')
})

function onBrandChange(brand) {
  listingBrand.value = brand
  router.replace({
    query: {
      ...route.query,
      brand: brand || undefined,
    }
  })
}

async function loadFacets() {
  try {
    const { data } = await catalogApi.getFacets({
      category: categorySlug.value !== 'all' ? categorySlug.value : undefined
    })
    if (data.brands) facetBrands.value = data.brands
    if (data.categories) facetCategories.value = data.categories
  } catch {
    facetCategories.value = (catalogStore.categories || []).map((c) => ({ slug: c.slug, name: c.name }))
  }
}

watch(categorySlug, () => {
  loadFacets()
})

onMounted(async () => {
  loadFacets()
  if (!catalogStore.categories.length) await catalogStore.fetchCategories()
  if (!catalogStore.collections.length) await catalogStore.fetchCollections()
})

function resetFilters() {
  listing.search.value = ''
  listing.ordering.value = '-created_at'
  onBrandChange('')
}
</script>

<style scoped>
.text-navy {
  color: var(--midad-text);
}
.text-jarir-red {
  color: var(--midad-primary);
}

.catalog-layout {
  display: flex;
  gap: 24px;
  align-items: flex-start;
}

.sidebar-col {
  width: 260px;
  flex-shrink: 0;
  position: sticky;
  top: 80px;
}

.cat-pill {
  background: #ffffff;
  border: 1px solid var(--jarir-border);
  padding: 6px 12px;
  min-height: 36px;
  display: inline-flex;
  align-items: center;
  border-radius: 16px;
  color: var(--midad-text-secondary);
  white-space: nowrap;
  transition: all 0.15s ease;
}

.cat-pill:hover {
  background: var(--midad-primary);
  color: #ffffff;
  border-color: var(--midad-primary);
}

.sort-select {
  border: 1px solid var(--jarir-border);
  border-radius: 6px;
  padding: 6px 10px;
  min-height: 36px;
  background: #ffffff;
  color: var(--midad-text);
  cursor: pointer;
}

.sort-select:focus {
  border-color: var(--midad-primary);
}

.catalog-loading {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (min-width: 768px) {
  .catalog-loading {
    grid-template-columns: repeat(3, 1fr);
  }
}
@media (min-width: 1024px) {
  .catalog-loading {
    grid-template-columns: repeat(4, 1fr);
  }
}
</style>
