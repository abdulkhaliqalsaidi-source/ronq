<template>
  <nav class="mega-menu-nav d-none d-lg-block" aria-label="التصفح الرئيسي">
    <div class="site-container nav-inner d-flex align-center justify-space-between">
      <!-- Mega Menu Dropdown Button -->
      <div
        class="mega-menu-wrapper"
        @mouseenter="isMenuOpen = true"
        @mouseleave="isMenuOpen = false"
      >
        <button class="nav-all-btn d-flex align-center" :class="{ active: isMenuOpen }">
          <v-icon size="20">mdi-menu</v-icon>
          <span class="font-weight-bold">جميع الأقسام</span>
          <v-icon size="16">mdi-chevron-down</v-icon>
        </button>

        <!-- Dropdown Mega Menu -->
        <div v-show="isMenuOpen" class="mega-dropdown jarir-card pa-4">
          <div class="mega-grid">
            <div
              v-for="(col, colIdx) in categoryColumns"
              :key="colIdx"
              class="mega-col"
            >
              <div v-for="cat in col" :key="cat.slug" class="mb-3">
                <router-link :to="`/category/${cat.slug}`" class="mega-col-title font-weight-bold d-flex align-center gap-1">
                  <v-icon size="18" color="#0096C7">mdi-chevron-left</v-icon>
                  {{ cat.name }}
                </router-link>
              </div>
            </div>
          </div>

          <!-- Bottom featured brands row inside dropdown -->
          <div v-if="featuredBrands.length > 0" class="mega-brands-bar border-t mt-3 pt-3 d-flex align-center justify-space-between text-caption">
            <span class="text-grey-darken-1 font-weight-bold">المتاجر الرسمية:</span>
            <div class="d-flex align-center ga-4 flex-wrap">
              <router-link
                v-for="brand in featuredBrands"
                :key="brand.slug"
                :to="`/brand/${brand.slug}`"
                class="brand-shortcut"
              >
                {{ brand.name }}
              </router-link>
            </div>
          </div>
        </div>
      </div>

      <!-- Fast Navigation Links -->
      <div class="d-flex align-center nav-links">
        <router-link to="/category/all?collection=عروض الأسبوع" class="nav-link text-jarir-red font-weight-bold">
          <v-icon size="16" class="me-1">mdi-fire</v-icon>
          عروض المتجر
        </router-link>
        <router-link
          v-for="cat in fastNavCategories"
          :key="cat.slug"
          :to="`/category/${cat.slug}`"
          class="nav-link"
        >
          {{ cat.name }}
        </router-link>
      </div>

      <!-- Right side: Special services links -->
      <div class="d-flex align-center nav-special-links">
        <router-link to="/installments" class="nav-link-special">
          <v-icon size="16" class="me-1">mdi-credit-card-clock-outline</v-icon>
          التقسيط بسعر الكاش
        </router-link>
        <router-link to="/warranty" class="nav-link-subtle">
          الضمان والصيانة
        </router-link>
      </div>
    </div>
  </nav>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useCatalogStore } from '@/stores/catalog'

const isMenuOpen = ref(false)
const catalogStore = useCatalogStore()

const categories = computed(() => catalogStore.categories || [])

const categoryColumns = computed(() => {
  const cats = categories.value
  const cols = [[], [], [], []]
  cats.forEach((cat, idx) => {
    cols[idx % 4].push(cat)
  })
  return cols
})

const fastNavCategories = computed(() => categories.value.slice(0, 6))
const featuredBrands = computed(() => (catalogStore.brands || []).slice(0, 6))

onMounted(() => {
  if (!catalogStore.categories.length) {
    catalogStore.fetchCategories()
  }
  if (!catalogStore.brands.length) {
    catalogStore.fetchBrands({ featured: 1 })
  }
})
</script>

<style scoped>
.mega-menu-nav {
  background: #ffffff;
  border-bottom: 2px solid #e5e7eb;
  position: relative;
  z-index: 80;
}

.nav-inner {
  height: 44px;
  gap: 12px;
}

.nav-links {
  flex: 1;
  min-width: 0;
  gap: 2px;
  overflow-x: auto;
  scrollbar-width: none;
}

.nav-links::-webkit-scrollbar {
  display: none;
}

.nav-special-links {
  gap: 12px;
  flex-shrink: 0;
}

.mega-menu-wrapper {
  position: relative;
  flex-shrink: 0;
}

.nav-all-btn {
  background: #1A2330;
  color: #ffffff;
  border: none;
  padding: 0 14px;
  height: 44px;
  gap: 6px;
  cursor: pointer;
  font-size: 0.84rem;
  white-space: nowrap;
  flex-shrink: 0;
  transition: background 0.15s ease;
}

.nav-all-btn:hover,
.nav-all-btn.active {
  background: #D4070E;
}

.nav-link {
  color: #1A2330;
  text-decoration: none;
  padding: 0 10px;
  height: 44px;
  display: flex;
  align-items: center;
  font-size: 0.84rem;
  font-weight: 600;
  white-space: nowrap;
  flex-shrink: 0;
  transition: color 0.15s ease;
}

.nav-link:hover {
  color: #D4070E;
}

.nav-link-special {
  color: #059669;
  text-decoration: none;
  font-weight: 700;
  font-size: 0.8rem;
  background: #ecfdf5;
  padding: 4px 10px;
  border-radius: 20px;
  display: flex;
  align-items: center;
  white-space: nowrap;
}

.nav-link-subtle {
  color: #6b7280;
  text-decoration: none;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
}

.nav-link-subtle:hover {
  color: #1A2330;
}

.text-jarir-red {
  color: #0096C7 !important;
}

/* Dropdown */
.mega-dropdown {
  position: absolute;
  top: 44px;
  right: 0;
  width: 900px;
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-top: 3px solid #0096C7;
  box-shadow: 0 12px 30px rgba(13, 34, 64, 0.12);
}

.mega-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.mega-col-title {
  display: flex;
  align-items: center;
  color: #1A2330;
  text-decoration: none;
  font-size: 0.9rem;
  margin-bottom: 10px;
  border-bottom: 1px solid #f3f4f6;
  padding-bottom: 6px;
}

.mega-col-title:hover {
  color: #0096C7;
}

.mega-col-links {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.mega-col-links a {
  color: #4b5563;
  text-decoration: none;
  font-size: 0.82rem;
  transition: color 0.15s ease;
}

.mega-col-links a:hover {
  color: #0096C7;
  padding-inline-start: 2px;
}

.brand-shortcut {
  color: #1A2330;
  text-decoration: none;
  font-weight: 600;
  transition: color 0.15s ease;
}

.brand-shortcut:hover {
  color: #0096C7;
}
</style>
