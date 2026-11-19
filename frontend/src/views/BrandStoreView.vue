<template>
  <div class="site-container py-6 brand-store-page">
    <!-- Breadcrumb -->
    <div class="text-caption text-grey-darken-1 mb-4 d-flex align-center gap-1">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">المتاجر الرسمية</span>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-jarir-red font-weight-bold">{{ brandName }}</span>
    </div>

    <!-- Brand Store Hero Banner & Header -->
    <div class="brand-hero jarir-card overflow-hidden mb-6 bg-white">
      <div class="brand-banner-area bg-navy pa-6 text-white d-flex flex-column flex-md-row justify-space-between align-md-center gap-4">
        <div class="d-flex align-center gap-4">
          <div class="brand-logo-circle bg-white pa-2 rounded-xs shadow-sm">
            <v-icon size="42" color="#1A2330">{{ brandIcon }}</v-icon>
          </div>
          <div>
            <div class="d-flex align-center gap-2">
              <h1 class="brand-title font-weight-black text-h5 mb-0">{{ brandName }}</h1>
              <span class="verified-store-badge">
                <v-icon size="14" color="#059669">mdi-check-decagram</v-icon>
                متجر رسمي معتمد
              </span>
            </div>
            <p class="brand-desc text-caption text-grey-lighten-2 mt-1 mb-0">
              تسوق جميع أجهزة ومنتجات {{ brandName }} الأصلية مع ضمان جرير لمدة 24 شهراً وخدمات الصيانة والتقسيط.
            </p>
          </div>
        </div>

        <div class="brand-stats d-flex gap-4 text-center">
          <div class="stat-box bg-white-10 pa-2 rounded-xs">
            <div class="font-weight-black text-body-1 text-white">{{ products.length }}</div>
            <div class="text-caption text-grey-lighten-2">منتج متاح</div>
          </div>
          <div class="stat-box bg-white-10 pa-2 rounded-xs">
            <div class="font-weight-black text-body-1 text-white">100%</div>
            <div class="text-caption text-grey-lighten-2">أصلي معتمد</div>
          </div>
        </div>
      </div>

      <!-- Quick Category Pills -->
      <div class="brand-pills-bar px-4 py-3 bg-grey-lighten-5 border-t d-flex align-center gap-2 overflow-x-auto">
        <span class="text-caption font-weight-bold text-grey-darken-2 ms-2">الأقسام:</span>
        <button
          class="category-pill"
          :class="{ active: selectedCategory === 'all' }"
          @click="selectedCategory = 'all'"
        >
          كل منتجات {{ brandName }}
        </button>
        <button
          v-for="cat in availableCategories"
          :key="cat"
          class="category-pill"
          :class="{ active: selectedCategory === cat }"
          @click="selectedCategory = cat"
        >
          {{ cat }}
        </button>
      </div>
    </div>

    <!-- Products Section -->
    <div class="products-header d-flex justify-space-between align-center mb-4">
      <div class="text-body-2 font-weight-bold text-navy">
        عرض ({{ filteredProducts.length }}) منتج
      </div>
      <div class="d-flex align-center gap-3">
        <!-- In stock toggle -->
        <v-switch
          v-model="inStockOnly"
          color="#D4070E"
          label="المتوفر فقط"
          density="compact"
          hide-details
          class="me-2"
        />
        <!-- Sort Select -->
        <v-select
          v-model="sortBy"
          :items="sortOptions"
          item-title="title"
          item-value="value"
          density="compact"
          variant="outlined"
          hide-details
          style="width: 170px;"
        />
      </div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="products-grid">
      <div v-for="n in 8" :key="n" class="jarir-card pa-4">
        <v-skeleton-loader type="image, article, button" />
      </div>
    </div>

    <!-- Empty state -->
    <div v-else-if="filteredProducts.length === 0" class="jarir-card py-12 text-center bg-white">
      <v-icon size="54" color="#d1d5db" class="mb-3">mdi-package-variant</v-icon>
      <h3 class="text-h6 font-weight-bold mb-2">لا توجد منتجات مطابقة حالياً</h3>
      <p class="text-grey mb-4 text-caption">جرّب تغيير فلاتر التصفية أو تصفح الأقسام الأخرى</p>
      <v-btn color="#D4070E" class="jarir-btn-primary" @click="selectedCategory = 'all'">إعادة تعيين</v-btn>
    </div>

    <!-- Products Grid -->
    <div v-else class="products-grid">
      <ProductCard
        v-for="product in filteredProducts"
        :key="product.id"
        :product="product"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import ProductCard from '@/components/ProductCard.vue'
import { catalogApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'

const route = useRoute()
const catalogStore = useCatalogStore()

const brandSlug = computed(() => route.params.slug || 'apple')
const loading = ref(false)
const products = ref([])
const selectedCategory = ref('all')
const inStockOnly = ref(false)
const sortBy = ref('featured')

const brandMap = {
  apple: { name: 'Apple', icon: 'mdi-apple' },
  samsung: { name: 'Samsung', icon: 'mdi-cellphone-text' },
  huawei: { name: 'Huawei', icon: 'mdi-cellphone-wireless' },
  playstation: { name: 'Sony PlayStation', icon: 'mdi-sony-playstation' },
  sony: { name: 'Sony', icon: 'mdi-sony-playstation' },
  hp: { name: 'HP', icon: 'mdi-laptop' },
  lenovo: { name: 'Lenovo', icon: 'mdi-laptop-account' },
  asus: { name: 'Asus', icon: 'mdi-laptop' },
  microsoft: { name: 'Microsoft', icon: 'mdi-microsoft' },
  xiaomi: { name: 'Xiaomi', icon: 'mdi-cellphone' },
}

const currentBrand = computed(() => {
  return (catalogStore.brands || []).find((b) => b.slug.toLowerCase() === brandSlug.value.toLowerCase())
})

const brandName = computed(() => currentBrand.value?.name || brandMap[brandSlug.value.toLowerCase()]?.name || brandSlug.value.toUpperCase())
const brandIcon = computed(() => brandMap[brandSlug.value.toLowerCase()]?.icon || 'mdi-tag')

const sortOptions = [
  { title: 'المميزة أولاً', value: 'featured' },
  { title: 'السعر: من الأقل', value: 'price_asc' },
  { title: 'السعر: من الأعلى', value: 'price_desc' },
  { title: 'الأعلى تقييماً', value: 'rating' },
]

async function loadBrandProducts() {
  loading.value = true
  try {
    const { data } = await catalogApi.getProducts({ brand: brandSlug.value })
    products.value = data.results || data || []
  } catch (err) {
    // Fallback: match from local store products
    products.value = (catalogStore.products || []).filter(
      (p) => p.name.toLowerCase().includes(brandSlug.value.toLowerCase()) ||
             (p.brand && String(p.brand).toLowerCase() === brandSlug.value.toLowerCase())
    )
  } finally {
    loading.value = false
  }
}

const availableCategories = computed(() => {
  const cats = new Set()
  products.value.forEach((p) => {
    if (p.category_name) cats.add(p.category_name)
    else if (p.category?.name) cats.add(p.category.name)
  })
  return Array.from(cats)
})

const filteredProducts = computed(() => {
  let list = [...products.value]

  if (selectedCategory.value !== 'all') {
    list = list.filter((p) => (p.category_name || p.category?.name) === selectedCategory.value)
  }

  if (inStockOnly.value) {
    list = list.filter((p) => p.stock_quantity > 0)
  }

  if (sortBy.value === 'price_asc') {
    list.sort((a, b) => Number(a.price) - Number(b.price))
  } else if (sortBy.value === 'price_desc') {
    list.sort((a, b) => Number(b.price) - Number(a.price))
  } else if (sortBy.value === 'rating') {
    list.sort((a, b) => (Number(b.rating_cache) || 0) - (Number(a.rating_cache) || 0))
  }

  return list
})

watch(() => route.params.slug, () => {
  loadBrandProducts()
})

onMounted(() => {
  loadBrandProducts()
  if (!catalogStore.brands.length) {
    catalogStore.fetchBrands()
  }
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.bg-navy {
  background: #1A2330;
}
.bg-white-10 {
  background: rgba(255, 255, 255, 0.1);
}
.text-jarir-red {
  color: #D4070E;
}

.brand-hero {
  border: 1px solid #e5e7eb;
}

.brand-logo-circle {
  width: 68px;
  height: 68px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid #e5e7eb;
}

.verified-store-badge {
  background: #ecfdf5;
  color: #059669;
  font-size: 0.74rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.category-pill {
  background: #ffffff;
  border: 1px solid #d1d5db;
  border-radius: 20px;
  padding: 4px 14px;
  font-size: 0.8rem;
  font-weight: 600;
  color: #4b5563;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.category-pill:hover,
.category-pill.active {
  background: #1A2330;
  color: #ffffff;
  border-color: #1A2330;
}

.products-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}
@media (min-width: 768px) {
  .products-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}
@media (min-width: 1024px) {
  .products-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}
</style>
