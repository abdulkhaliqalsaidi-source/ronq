<template>
  <main class="site-container py-6 compare-page">
    <!-- Breadcrumb -->
    <nav class="breadcrumbs text-caption text-grey-darken-1 mb-4 d-flex align-center gap-1" aria-label="مسار التصفح">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">مقارنة المنتجات</span>
    </nav>

    <!-- Header Section -->
    <div class="d-flex flex-column flex-sm-row justify-space-between align-sm-center gap-3 mb-6 pb-4 border-b">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">
          مقارنة المواصفات
          <span class="text-caption text-grey font-weight-regular ms-2">
            ({{ compareStore.count }} من 4 منتجات كحد أقصى)
          </span>
        </h1>
        <p class="text-caption text-grey-darken-1 mb-0">
          قارن بين أحدث الأجهزة والمواصفات الفنية لتتخذ قرار الشراء الأنسب لك.
        </p>
      </div>

      <div class="d-flex align-center gap-2" v-if="compareStore.count > 0">
        <v-btn
          variant="outlined"
          color="grey-darken-1"
          size="small"
          prepend-icon="mdi-trash-can-outline"
          @click="compareStore.clear()"
        >
          مسح المقارنة
        </v-btn>
        <v-btn
          variant="flat"
          color="#D4070E"
          size="small"
          prepend-icon="mdi-plus"
          to="/category/all"
        >
          إضافة منتج آخر
        </v-btn>
      </div>
    </div>

    <!-- Empty State -->
    <div v-if="compareStore.count === 0" class="empty-compare jarir-card pa-8 text-center bg-white my-6">
      <v-icon size="64" color="#9ca3af" class="mb-4">mdi-scale-balance</v-icon>
      <h2 class="text-h6 font-weight-bold text-navy mb-2">قائمة المقارنة فارغة</h2>
      <p class="text-body-2 text-grey-darken-1 mb-6 max-w-md mx-auto">
        لم تقم بإضافة أي منتجات للمقارنة بعد. يمكنك إضافة ما يصل إلى 4 منتجات لمقارنة أسعارها ومواصفاتها الفنية جنباً إلى جنب.
      </p>
      <v-btn
        color="#D4070E"
        size="large"
        class="font-weight-bold"
        to="/category/all"
        prepend-icon="mdi-magnify"
      >
        تصفح كتالوج مداد
      </v-btn>
    </div>

    <!-- Comparison Table / Matrix -->
    <div v-else class="compare-matrix jarir-card bg-white overflow-hidden mb-8">
      <div class="table-responsive">
        <table class="compare-table">
          <!-- Top Row: Products basic cards -->
          <thead>
            <tr>
              <th class="spec-label-col bg-grey-lighten-4">المنتج</th>
              <th
                v-for="item in compareStore.items"
                :key="item.id"
                class="product-cell text-center pa-4"
              >
                <div class="product-top-card d-flex flex-column align-center">
                  <div class="product-img-wrap mb-3 position-relative">
                    <button
                      class="remove-item-btn"
                      title="إزالة من المقارنة"
                      @click="compareStore.remove(item.id)"
                    >
                      <v-icon size="16">mdi-close</v-icon>
                    </button>
                    <img :src="item.primary_image || '/assets/placeholder-product.svg'" :alt="item.name" class="compare-img" />
                  </div>

                  <span v-if="item.brand_name" class="text-caption text-grey font-weight-bold mb-1">
                    {{ item.brand_name }}
                  </span>
                  <router-link
                    :to="`/product/${item.slug}`"
                    class="product-title font-weight-bold text-body-2 text-navy text-decoration-none mb-2"
                  >
                    {{ item.name }}
                  </router-link>

                  <div class="product-pricing d-flex align-baseline justify-center flex-wrap ga-2 mb-3">
                    <span v-if="item.compare_at_price" class="old-price text-caption text-grey text-decoration-line-through">
                      {{ formatPrice(item.compare_at_price) }}
                    </span>
                    <span class="price text-h6 font-weight-black text-jarir-red">
                      {{ formatPrice(item.price) }}
                    </span>
                  </div>

                  <v-btn
                    block
                    color="#D4070E"
                    size="small"
                    class="font-weight-bold mb-2"
                    :disabled="!item.is_in_stock"
                    prepend-icon="mdi-cart-plus"
                    @click="addToCart(item)"
                  >
                    {{ item.is_in_stock ? 'أضف للسلة' : 'غير متوفر' }}
                  </v-btn>
                </div>
              </th>
            </tr>
          </thead>

          <tbody>
            <!-- General Info Header -->
            <tr class="section-row bg-grey-lighten-4">
              <td :colspan="compareStore.count + 1" class="font-weight-black text-navy px-4 py-2">
                المعلومات العامة والتوفر
              </td>
            </tr>

            <!-- Availability -->
            <tr>
              <td class="spec-label-col">حالة التوفر</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3">
                <span :class="item.is_in_stock ? 'text-success font-weight-bold' : 'text-error font-weight-bold'">
                  <v-icon size="16" :color="item.is_in_stock ? '#059669' : '#dc2626'">
                    {{ item.is_in_stock ? 'mdi-check-circle' : 'mdi-close-circle' }}
                  </v-icon>
                  {{ item.is_in_stock ? 'متوفر بالمخزون' : 'غير متوفر حالياً' }}
                </span>
              </td>
            </tr>

            <!-- Rating -->
            <tr>
              <td class="spec-label-col">التقييم</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3">
                <div class="d-flex align-center justify-center gap-1">
                  <v-icon size="16" color="#eab308">mdi-star</v-icon>
                  <span class="font-weight-bold text-navy">{{ Number(item.rating_cache || 0).toFixed(1) }}</span>
                  <span class="text-caption text-grey">({{ item.reviews_count_cache || 0 }})</span>
                </div>
              </td>
            </tr>

            <!-- Category -->
            <tr>
              <td class="spec-label-col">القسم</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3 text-caption text-grey-darken-2">
                {{ item.category_name || '—' }}
              </td>
            </tr>

            <!-- Warranty -->
            <tr>
              <td class="spec-label-col">الضمان</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3 text-caption text-grey-darken-2">
                <v-icon size="16" color="#059669">mdi-shield-check</v-icon>
                ضمان مداد سنتين
              </td>
            </tr>

            <!-- Dynamic Specs Rows -->
            <tr v-if="allSpecKeys.length > 0" class="section-row bg-grey-lighten-4">
              <td :colspan="compareStore.count + 1" class="font-weight-black text-navy px-4 py-2">
                المواصفات الفنية
              </td>
            </tr>

            <tr v-for="key in allSpecKeys" :key="key">
              <td class="spec-label-col">{{ key }}</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3 text-body-2 text-grey-darken-3">
                {{ item.attributes?.[key] || '—' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <v-snackbar v-model="snackOpen" color="success" timeout="2000">
      تمت إضافة المنتج إلى سلة التسوق
    </v-snackbar>
  </main>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useCompareStore } from '@/stores/compare'
import { useCartStore } from '@/stores/cart'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'

const compareStore = useCompareStore()
const cartStore = useCartStore()
const catalogStore = useCatalogStore()

const snackOpen = ref(false)

function formatPrice(val) {
  return formatCurrency(val, catalogStore.storeSettings?.currency)
}

function addToCart(item) {
  cartStore.addItem(item, 1)
  snackOpen.value = true
}

// Gather all unique specification keys across comparing items
const allSpecKeys = computed(() => {
  const keys = new Set()
  compareStore.items.forEach((p) => {
    if (p.attributes && typeof p.attributes === 'object') {
      Object.keys(p.attributes).forEach((k) => keys.add(k))
    }
  })
  return Array.from(keys)
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.compare-page {
  min-height: 70vh;
}

.table-responsive {
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.compare-table {
  width: 100%;
  border-collapse: collapse;
}

.compare-table th,
.compare-table td {
  border: 1px solid #e5e7eb;
}

.spec-label-col {
  width: 220px;
  min-width: 180px;
  font-weight: 700;
  color: #374151;
  font-size: 0.85rem;
  padding: 12px 16px;
  background-color: #f9fafb;
}

.product-cell {
  min-width: 230px;
  max-width: 280px;
  vertical-align: top;
}

.product-top-card {
  width: 100%;
}

.product-img-wrap {
  width: 140px;
  height: 140px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.compare-img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
}

.remove-item-btn {
  position: absolute;
  top: 0;
  inset-inline-end: 0;
  background: #f3f4f6;
  border: 1px solid #d1d5db;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #6b7280;
  transition: all 0.15s ease;
}

.remove-item-btn:hover {
  background: #fee2e2;
  color: #D4070E;
  border-color: #fca5a5;
}

.product-title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  height: 2.8em;
  line-height: 1.4;
}

.product-title:hover {
  color: #D4070E;
}

.section-row td {
  font-size: 0.9rem;
  border-top: 2px solid #d1d5db;
}
</style>
