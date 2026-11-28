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
          مقارنة المنتجات والعروض
          <span class="text-caption text-grey font-weight-regular ms-2">
            ({{ compareStore.count }} من 4 منتجات كحد أقصى)
          </span>
        </h1>
        <p class="text-caption text-grey-darken-1 mb-0">
          قارني بين منتجات العناية والجمال والعطور والمكونات والأسعار لتختاري الأنسب لكِ.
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
          color="#181818"
          size="small"
          class="text-white"
          prepend-icon="mdi-plus"
          to="/category/all"
        >
          إضافة منتج آخر
        </v-btn>
      </div>
    </div>

    <!-- Empty State -->
    <div v-if="compareStore.count === 0" class="empty-compare jarir-card pa-8 text-center bg-white my-6">
      <v-icon size="64" color="#9E1F63" class="mb-4">mdi-scale-balance</v-icon>
      <h2 class="text-h6 font-weight-bold text-navy mb-2">قائمة المقارنة فارغة</h2>
      <p class="text-body-2 text-grey-darken-1 mb-6 max-w-md mx-auto">
        لم يتم إضافة أي منتجات للمقارنة بعد. يمكنك إضافة ما يصل إلى 4 منتجات لمقارنة أسعارها ومكوناتها وخصائصها جنباً إلى جنب.
      </p>
      <v-btn
        color="#181818"
        size="large"
        class="font-weight-bold text-white"
        to="/category/all"
        prepend-icon="mdi-magnify"
      >
        تصفح دليل رَوْنَق للجمال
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
                      type="button"
                      class="remove-item-btn"
                      title="إزالة من المقارنة"
                      aria-label="إزالة من المقارنة"
                      @click="compareStore.remove(item.id)"
                    >
                      <v-icon size="16">mdi-close</v-icon>
                    </button>
                    <img :src="item.primary_image || '/placeholder-product.svg'" :alt="item.name" class="compare-img" />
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

                  <div class="product-pricing d-flex flex-column align-center ga-1 mb-3">
                    <span v-if="item.affiliate_summary?.best_price_sar" class="price text-h6 font-weight-black text-jarir-red">
                      {{ formatAffiliatePrice(item.affiliate_summary.best_price_sar) }}
                    </span>
                    <span v-else class="text-caption text-grey-darken-1">{{ $t('affiliate.noOffers') }}</span>
                    <router-link :to="`/product/${item.slug}`" class="text-caption">{{ $t('affiliate.comparePrices') }}</router-link>
                  </div>
                </div>
              </th>
            </tr>
          </thead>

          <tbody>
            <!-- General Info Header -->
            <tr class="section-row bg-grey-lighten-4">
              <td :colspan="compareStore.count + 1" class="font-weight-black text-navy px-4 py-2">
                المعلومات العامة والتقييم
              </td>
            </tr>

            <!-- Rating -->
            <tr>
              <td class="spec-label-col">التقييم</td>
              <td v-for="item in compareStore.items" :key="item.id" class="text-center py-3">
                <div class="d-flex align-center justify-center gap-1">
                  <v-icon size="16" color="#D4AF37">mdi-star</v-icon>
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

            <!-- Dynamic Specs Rows -->
            <tr v-if="allSpecKeys.length > 0" class="section-row bg-grey-lighten-4">
              <td :colspan="compareStore.count + 1" class="font-weight-black text-navy px-4 py-2">
                الخصائص والمكونات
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

  </main>
</template>

<script setup>
import { computed } from 'vue'
import { useCompareStore } from '@/stores/compare'
import { formatCurrency } from '@/utils/currency'
import { usePageSeo } from '@/composables/usePageSeo'

usePageSeo()

const compareStore = useCompareStore()

function formatAffiliatePrice(val) {
  return formatCurrency(val, 'SAR')
}

const allSpecKeys = computed(() => {
  const keys = new Set()
  compareStore.items.forEach((p) => {
    if (p.attributes && typeof p.attributes === 'object') {
      Object.keys(p.attributes)
        .filter((k) => !String(k).startsWith('_'))
        .forEach((k) => keys.add(k))
    }
  })
  return Array.from(keys)
})
</script>

<style scoped>
.text-navy {
  color: var(--midad-text);
}
.text-jarir-red {
  color: var(--midad-primary);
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
  border: 1px solid var(--jarir-border);
}

.spec-label-col {
  width: 220px;
  min-width: 180px;
  font-weight: 700;
  color: var(--midad-text);
  font-size: 0.85rem;
  padding: 12px 16px;
  background-color: var(--midad-ivory);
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
  background: var(--midad-ivory);
  border: 1px solid var(--jarir-border);
  border-radius: 50%;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--midad-text-secondary);
  transition: all 0.15s ease;
}

.remove-item-btn:hover {
  background: var(--midad-primary-light);
  color: var(--midad-primary);
  border-color: var(--midad-primary-border);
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
  color: var(--midad-primary);
}

.section-row td {
  font-size: 0.9rem;
  border-top: 2px solid var(--jarir-border);
}
</style>
