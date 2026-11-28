<script setup>
import { shallowRef, computed, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useCatalogStore } from '@/stores/catalog'

const isMenuOpen = shallowRef(false)
const { locale } = useI18n()
const catalogStore = useCatalogStore()

const isArabic = computed(() => locale.value === 'ar')
const categories = computed(() => {
  if (catalogStore.categoryTree && catalogStore.categoryTree.length) {
    return catalogStore.categoryTree
  }
  return (catalogStore.categories || []).filter((c) => !c.parent)
})

function categoryLabel(cat) {
  if (!isArabic.value && cat?.name_en) return cat.name_en
  return cat?.name || ''
}

function brandLabel(brand) {
  if (!isArabic.value && brand?.name_en) return brand.name_en
  return brand?.name || ''
}

const categoryColumns = computed(() => {
  const cats = categories.value
  const cols = [[], [], [], []]
  cats.forEach((cat, idx) => {
    cols[idx % 4].push(cat)
  })
  return cols
})

const fastNavCategories = computed(() => categories.value.slice(0, 7))
const featuredBrands = computed(() => (catalogStore.brands || []).slice(0, 8))

onMounted(() => {
  if (!catalogStore.categoryTree.length) {
    catalogStore.fetchCategoryTree()
  }
  if (!catalogStore.categories.length) {
    catalogStore.fetchCategories()
  }
  if (!catalogStore.brands.length) {
    catalogStore.fetchBrands({ featured: 1 })
  }
})
</script>

<template>
  <nav class="mega-menu-nav d-none d-lg-block" :aria-label="$t('nav.allCategories')">
    <div class="site-container nav-inner">
      <div
        class="mega-menu-wrapper"
        @mouseenter="isMenuOpen = true"
        @mouseleave="isMenuOpen = false"
      >
        <button
          type="button"
          class="nav-all-btn"
          :class="{ active: isMenuOpen }"
          :aria-expanded="isMenuOpen"
          @click="isMenuOpen = !isMenuOpen"
        >
          <v-icon size="18">mdi-apps</v-icon>
          <span>{{ $t('nav.allCategories') }}</span>
          <v-icon size="15">mdi-chevron-down</v-icon>
        </button>

        <div v-show="isMenuOpen" class="mega-dropdown pa-6">
          <div class="mega-grid">
            <div v-for="(col, colIdx) in categoryColumns" :key="colIdx" class="mega-col">
              <div v-for="cat in col" :key="cat.slug" class="mb-4">
                <router-link :to="`/category/${cat.slug}`" class="mega-col-title" @click="isMenuOpen = false">
                  <span>{{ categoryLabel(cat) }}</span>
                  <v-icon size="16" color="#9E1F63">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
                </router-link>
                <ul v-if="cat.children && cat.children.length" class="mega-sublist">
                  <li v-for="child in cat.children" :key="child.slug">
                    <router-link :to="`/category/${child.slug}`" class="mega-sublink" @click="isMenuOpen = false">
                      {{ categoryLabel(child) }}
                    </router-link>
                  </li>
                </ul>
              </div>
            </div>
          </div>

          <div v-if="featuredBrands.length > 0" class="mega-brands-bar">
            <span class="brands-bar-label">{{ $t('home.featuredBrands') }}</span>
            <div class="d-flex align-center ga-2 flex-wrap">
              <router-link
                v-for="brand in featuredBrands"
                :key="brand.slug"
                :to="`/brand/${brand.slug}`"
                class="brand-shortcut"
                @click="isMenuOpen = false"
              >
                <img v-if="brand.logo" :src="brand.logo" :alt="brandLabel(brand)" class="mega-brand-thumb" />
                <span>{{ brandLabel(brand) }}</span>
              </router-link>
            </div>
          </div>
        </div>
      </div>

      <div class="nav-links">
        <router-link
          v-for="cat in fastNavCategories"
          :key="cat.slug"
          :to="`/category/${cat.slug}`"
          class="nav-link"
        >
          {{ categoryLabel(cat) }}
        </router-link>
      </div>

      <div class="nav-special-links">
        <router-link to="/compare" class="nav-link-pill">
          <v-icon size="15">mdi-scale-balance</v-icon>
          <span>{{ $t('nav.compare') }}</span>
        </router-link>
      </div>
    </div>
  </nav>
</template>

<style scoped>
.mega-menu-nav {
  background: #FFFFFF;
  border-bottom: 1px solid var(--jarir-border);
  position: relative;
  z-index: 80;
}

.nav-inner {
  min-height: 48px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
}

.mega-menu-wrapper {
  position: relative;
  flex-shrink: 0;
}

.nav-all-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--midad-obsidian);
  color: #FFFFFF;
  border: none;
  border-radius: 999px;
  padding: 7px 16px;
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s ease;
}

.nav-all-btn:hover,
.nav-all-btn.active {
  background: var(--midad-primary);
}

.nav-links {
  display: flex;
  align-items: center;
  flex: 1 1 auto;
  min-width: 0;
  gap: 6px;
  overflow-x: auto;
  scrollbar-width: none;
}

.nav-links::-webkit-scrollbar {
  display: none;
}

.nav-link {
  color: var(--midad-obsidian);
  text-decoration: none;
  padding: 0 12px;
  height: 48px;
  display: inline-flex;
  align-items: center;
  font-size: 0.84rem;
  font-weight: 700;
  white-space: nowrap;
  border-bottom: 2px solid transparent;
  transition: color 0.15s ease, border-color 0.15s ease;
}

.nav-link:hover,
.nav-link.router-link-active {
  color: var(--midad-primary);
  border-bottom-color: var(--midad-primary);
}

.nav-special-links {
  flex-shrink: 0;
}

.nav-link-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--midad-primary-light);
  color: var(--midad-primary);
  border: 1px solid var(--midad-primary-border);
  border-radius: 999px;
  padding: 5px 14px;
  font-size: 0.8rem;
  font-weight: 700;
  text-decoration: none;
  transition: all 0.15s ease;
}

.nav-link-pill:hover {
  background: var(--midad-primary);
  color: #FFFFFF;
}

.mega-dropdown {
  position: absolute;
  top: calc(100% + 1px);
  inset-inline-start: 0;
  width: min(940px, calc(100vw - 32px));
  background: #FFFFFF;
  border: 1px solid var(--jarir-border);
  border-top: 3px solid var(--midad-primary);
  border-radius: 0 0 16px 16px;
  box-shadow: var(--jarir-shadow-md);
}

.mega-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.mega-col-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--midad-obsidian);
  font-weight: 800;
  font-size: 0.88rem;
  text-decoration: none;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--jarir-border);
  margin-bottom: 8px;
}

.mega-col-title:hover {
  color: var(--midad-primary);
}

.mega-sublist {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.mega-sublink {
  color: var(--midad-text-secondary);
  font-size: 0.82rem;
  font-weight: 500;
  text-decoration: none;
}

.mega-sublink:hover {
  color: var(--midad-primary);
}

.mega-brands-bar {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--jarir-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.brands-bar-label {
  font-size: 0.8rem;
  font-weight: 800;
  color: var(--midad-obsidian);
}

.brand-shortcut {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  background: #F7F7F7;
  border: 1px solid var(--jarir-border);
  color: var(--midad-obsidian);
  font-size: 0.78rem;
  font-weight: 700;
  text-decoration: none;
}

.brand-shortcut:hover {
  border-color: var(--midad-primary);
  color: var(--midad-primary);
  background: var(--midad-primary-light);
}

.mega-brand-thumb {
  width: 20px;
  height: 20px;
  object-fit: contain;
}
</style>
