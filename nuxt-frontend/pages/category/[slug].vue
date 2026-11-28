<script setup lang="ts">
import { computed, ref, shallowRef, watch } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { useCatalogStore } from '~/stores/catalog'
import { useCatalogListing } from '~/composables/useCatalogListing'
import { catalogApi } from '~/composables/useApi'
import { usePageSeo } from '~/composables/usePageSeo'
import FacetSidebar from '~/components/catalog/FacetSidebar.vue'
import ProductGrid from '~/components/catalog/ProductGrid.vue'
import type { Brand, Category } from '~/types/catalog'

const route = useRoute()
const router = useRouter()
const { isArabic } = useAppLocale()
const catalogStore = useCatalogStore()

const categorySlug = computed(() => String(route.params.slug || 'all'))
const collectionSlug = computed(() => String(route.query.collection || ''))
const listingBrand = shallowRef(String(route.query.brand || ''))

const availableCategories = computed(() => catalogStore.categories || [])
const rootCategories = computed(() => availableCategories.value.filter((item) => !item.parent))
const collection = computed(() =>
  (catalogStore.collections || []).find((item) => item.slug === collectionSlug.value)
)
const category = computed(() =>
  availableCategories.value.find((item) => item.slug === categorySlug.value)
)

function categoryLabel(cat: Category): string {
  if (!isArabic.value && cat?.name_en) return cat.name_en
  return cat?.name || ''
}

const pageTitle = computed(() => {
  const col = collection.value as { name_en?: string; name?: string; title?: string } | undefined
  return (
    (!isArabic.value && col?.name_en ? col.name_en : col?.name || col?.title) ||
    (listingBrand.value ? `منتجات ${listingBrand.value.toUpperCase()}` : null) ||
    (category.value ? categoryLabel(category.value) : null) ||
    (categorySlug.value === 'all' ? (isArabic.value ? 'جميع المنتجات' : 'All Products') : 'منتجات رَوْنَق')
  )
})

const listing = useCatalogListing({
  categorySlug,
  collectionSlug,
  brandSlug: listingBrand,
  initialSearch: String(route.query.q || route.query.search || ''),
})

const mobileFilterDrawer = shallowRef(false)
const facetBrands = ref<Array<Brand & { count?: number }>>([])
const facetCategories = ref<Category[]>([])

const { refreshSeo } = usePageSeo(() => ({
  title: category.value?.seo_title || `${pageTitle.value} | رَوْنَق`,
  description: category.value?.seo_description || category.value?.description || `تصفح ${pageTitle.value} وقارن الأسعار عبر المتاجر الشريكة.`,
  canonical: category.value?.canonical_url || undefined,
  robots: category.value?.robots_directive || 'index, follow',
}))

async function loadFacets() {
  try {
    const { data } = await catalogApi.getFacets({
      category: categorySlug.value !== 'all' ? categorySlug.value : undefined,
    })
    if (Array.isArray(data.brands)) facetBrands.value = data.brands as Array<Brand & { count?: number }>
    if (Array.isArray(data.categories)) facetCategories.value = data.categories as Category[]
  } catch {
    facetCategories.value = (catalogStore.categories || []).map((c) => ({ ...c }))
  }
}

await useAsyncData(
  () => `category-ssr:${categorySlug.value}:${collectionSlug.value}:${listingBrand.value}:${listing.search.value}`,
  async () => {
    await Promise.allSettled([
      catalogStore.fetchCategories(),
      catalogStore.fetchCollections(),
      listing.fetchPage(1, false),
      loadFacets(),
      refreshSeo(),
    ])
    return true
  },
  { watch: [categorySlug, collectionSlug] }
)

watch(() => route.query.q || route.query.search, (value) => {
  listing.search.value = String(value || '')
})

watch(() => route.query.brand, (value) => {
  listingBrand.value = String(value || '')
})

function onBrandChange(brand: string) {
  listingBrand.value = brand
  void router.replace({
    query: {
      ...route.query,
      brand: brand || undefined,
    },
  })
}

function resetFilters() {
  listing.search.value = ''
  listing.ordering.value = '-created_at'
  onBrandChange('')
}
</script>

<template>
  <main class="site-container jarir-category-page py-6">
    <nav class="breadcrumbs d-flex align-center ga-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</NuxtLink>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">{{ pageTitle }}</span>
    </nav>

    <div class="category-header d-flex flex-column flex-sm-row justify-space-between align-sm-center ga-3 pb-4 mb-6 border-b">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">{{ pageTitle }}</h1>
        <p v-if="category?.description" class="text-body-2 text-grey-darken-1 mb-1">
          {{ category.description }}
        </p>
        <p v-if="listing.totalCount.value" class="text-caption text-grey-darken-1 mb-0">
          عرض {{ listing.totalCount.value.toLocaleString('ar-SA') }} منتج
        </p>
      </div>

      <nav v-if="categorySlug === 'all'" class="category-pills-row d-flex ga-2 overflow-x-auto" aria-label="الأقسام">
        <NuxtLink v-for="item in rootCategories" :key="item.slug" :to="`/category/${item.slug}`" class="cat-pill text-caption text-decoration-none">
          {{ categoryLabel(item) }}
        </NuxtLink>
      </nav>
    </div>

    <div class="catalog-layout">
      <div class="d-none d-md-block sidebar-col">
        <FacetSidebar
          :categories="facetCategories"
          :current-category="categorySlug"
          :brands="facetBrands"
          :selected-brand="listingBrand"
          @update:selected-brand="onBrandChange"
          @select-category="(slug) => router.push(`/category/${slug}`)"
          @reset="resetFilters"
        />
      </div>

      <div class="content-col flex-1">
        <div class="control-bar jarir-card bg-white pa-3 mb-4 d-flex flex-wrap justify-space-between align-center ga-3">
          <v-btn class="d-md-none" variant="outlined" color="#9E1F63" size="small" prepend-icon="mdi-tune-variant" @click="mobileFilterDrawer = true">
            تصفية النتائج
          </v-btn>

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

          <div class="d-flex align-center ga-2">
            <span class="text-caption font-weight-bold text-grey-darken-2 d-none d-sm-inline">ترتيب حسب:</span>
            <select v-model="listing.ordering.value" aria-label="ترتيب المنتجات" class="sort-select text-caption font-weight-medium">
              <option value="-created_at">الأحدث</option>
              <option value="-rating_cache">الأعلى تقييماً</option>
              <option value="name">الاسم أبجدياً</option>
            </select>
          </div>
        </div>

        <v-alert v-if="listing.error.value" type="error" variant="tonal" class="mb-4" closable>
          {{ listing.error.value }}
          <template #append>
            <v-btn variant="text" color="error" @click="listing.refresh">إعادة المحاولة</v-btn>
          </template>
        </v-alert>

        <div v-if="listing.loading.value && !listing.products.value.length" class="catalog-loading">
          <v-skeleton-loader v-for="index in 8" :key="index" type="card" />
        </div>

        <ProductGrid v-else-if="listing.products.value.length" :products="listing.products.value" />

        <div v-else-if="!listing.loading.value" class="empty-products jarir-card bg-white pa-8 text-center my-6">
          <v-icon size="48" color="#8A7060" class="mb-3">mdi-package-variant-closed</v-icon>
          <h2 class="text-h6 font-weight-bold text-navy mb-2">لا توجد منتجات مطابقة للبحث أو التصفية</h2>
          <p class="text-body-2 text-grey-darken-1 mb-4">جرّب تغيير كلمات البحث أو تخفيف شروط التصفية.</p>
          <v-btn color="#181818" variant="flat" size="small" class="font-weight-bold text-white" @click="resetFilters">
            إعادة ضبط خيارات التصفية
          </v-btn>
        </div>

        <div v-if="listing.hasMore.value" class="d-flex justify-center mt-6">
          <v-btn color="#181818" variant="outlined" size="large" class="font-weight-bold px-8" :loading="listing.loading.value" @click="listing.loadMore">
            تحميل المزيد من المنتجات
          </v-btn>
        </div>
      </div>
    </div>

    <v-bottom-sheet v-model="mobileFilterDrawer" class="d-lg-none">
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
          @update:selected-brand="onBrandChange"
          @select-category="(slug) => { router.push(`/category/${slug}`); mobileFilterDrawer = false }"
          @reset="resetFilters"
        />
        <v-btn block color="#181818" class="font-weight-bold mt-4 text-white" @click="mobileFilterDrawer = false">
          تطبيق الفلاتر
        </v-btn>
      </v-card>
    </v-bottom-sheet>
  </main>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
.text-jarir-red { color: var(--midad-primary); }
.catalog-layout { display: flex; gap: 24px; align-items: flex-start; }
.sidebar-col { width: 260px; flex-shrink: 0; position: sticky; top: 80px; }
.cat-pill { background: #ffffff; border: 1px solid var(--jarir-border); padding: 6px 12px; min-height: 36px; display: inline-flex; align-items: center; border-radius: 16px; color: var(--midad-text-secondary); white-space: nowrap; transition: all 0.15s ease; }
.cat-pill:hover { background: var(--midad-primary); color: #ffffff; border-color: var(--midad-primary); }
.sort-select { border: 1px solid var(--jarir-border); border-radius: 6px; padding: 6px 10px; min-height: 36px; background: #ffffff; color: var(--midad-text); cursor: pointer; }
.sort-select:focus { border-color: var(--midad-primary); }
.catalog-loading { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
@media (min-width: 768px) { .catalog-loading { grid-template-columns: repeat(3, 1fr); } }
@media (min-width: 1024px) { .catalog-loading { grid-template-columns: repeat(4, 1fr); } }
</style>
