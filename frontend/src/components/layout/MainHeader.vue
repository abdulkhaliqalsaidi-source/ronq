<script setup>
import { computed, ref, shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { setLocale } from '@/i18n'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'
import { useCatalogStore } from '@/stores/catalog'
import { searchApi } from '@/api'
import TopAnnouncementBar from './TopAnnouncementBar.vue'

defineEmits(['toggle-mobile-nav'])

const router = useRouter()
const { locale, t } = useI18n()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const catalogStore = useCatalogStore()

const isArabic = computed(() => locale.value === 'ar')
const searchInputRef = ref(null)
const searchText = shallowRef('')
const showSuggestions = shallowRef(false)
const suggestions = ref([])
const recentSearches = ref(JSON.parse(localStorage.getItem('jarir_search_history') || '[]'))

const wishlistCount = computed(() => wishlistStore.count)
const compareCount = computed(() => compareStore.count)
const storeName = computed(() => catalogStore.storeSettings?.store_name || 'رَوْنَق')
const storeTagline = computed(() => catalogStore.storeSettings?.tagline || 'رونقكِ بأفضل سعر')
const displayStoreName = computed(() => (isArabic.value ? storeName.value : t('brand.name')))
const displayTagline = computed(() => (isArabic.value ? storeTagline.value : t('brand.slogan')))
const storeLogo = computed(() => catalogStore.storeSettings?.logo || '/assets/rawnaq/logo-mark.svg')

function toggleLanguage() {
  setLocale(isArabic.value ? 'en' : 'ar')
}

function formatAffiliatePrice(price) {
  return new Intl.NumberFormat(isArabic.value ? 'ar-SA' : 'en', {
    style: 'currency',
    currency: 'SAR',
    maximumFractionDigits: 2,
  }).format(Number(price))
}

let debounceTimer = null
function onSearchInput() {
  clearTimeout(debounceTimer)
  const q = searchText.value.trim()
  if (!q) {
    suggestions.value = []
    return
  }
  debounceTimer = setTimeout(async () => {
    try {
      const res = await searchApi.suggest(q)
      if (res.data && Array.isArray(res.data.products) && res.data.products.length > 0) {
        suggestions.value = res.data.products
        return
      }
    } catch {
      // Fallback to local catalog products
    }
    const matched = (catalogStore.products || [])
      .filter((p) => p.name.toLowerCase().includes(q.toLowerCase()))
      .slice(0, 5)
    suggestions.value = matched
  }, 200)
}

function handleSearch() {
  const query = searchText.value.trim()
  if (!query) return
  saveSearchTerm(query)
  showSuggestions.value = false
  router.push({ path: '/category/all', query: { search: query } })
}

function selectSuggestion(item) {
  saveSearchTerm(item.name)
  showSuggestions.value = false
  router.push(`/product/${item.slug}`)
}

function applySearchTerm(term) {
  searchText.value = term
  handleSearch()
}

function saveSearchTerm(term) {
  const current = recentSearches.value.filter((item) => item !== term)
  current.unshift(term)
  const trimmed = current.slice(0, 6)
  recentSearches.value = trimmed
  localStorage.setItem('jarir_search_history', JSON.stringify(trimmed))
}

function clearHistory() {
  recentSearches.value = []
  localStorage.removeItem('jarir_search_history')
}

function focusSearchBar() {
  window.scrollTo({ top: 0, behavior: 'smooth' })
  searchInputRef.value?.focus()
  showSuggestions.value = true
}

defineExpose({ focusSearchBar })

const vClickOutside = {
  mounted(el, binding) {
    el._clickOutside = (event) => {
      if (!(el === event.target || el.contains(event.target))) {
        binding.value(event)
      }
    }
    document.addEventListener('click', el._clickOutside)
  },
  unmounted(el) {
    document.removeEventListener('click', el._clickOutside)
  },
}
</script>

<template>
  <header class="store-header">
    <TopAnnouncementBar />

    <div class="site-container header-main">
      <!-- Mobile menu trigger -->
      <button
        type="button"
        class="mobile-menu-btn d-lg-none"
        :aria-label="$t('nav.menu')"
        @click="$emit('toggle-mobile-nav')"
      >
        <v-icon size="24">mdi-menu</v-icon>
      </button>

      <!-- Brand Logo -->
      <router-link to="/" class="brand-logo" :aria-label="`${displayStoreName} — ${$t('nav.home')}`">
        <img :src="storeLogo" :alt="displayStoreName" class="logo-img" />
        <div class="brand-text">
          <div class="brand-name">{{ displayStoreName }}</div>
          <div class="brand-tagline d-none d-sm-block">{{ displayTagline }}</div>
        </div>
      </router-link>

      <!-- Nice One Signature Pill Search Bar -->
      <div class="search-container" v-click-outside="() => (showSuggestions = false)">
        <form class="header-search" role="search" @submit.prevent="handleSearch">
          <input
            ref="searchInputRef"
            v-model="searchText"
            type="search"
            :placeholder="$t('search.placeholder')"
            :aria-label="$t('search.placeholder')"
            @focus="showSuggestions = true"
            @input="onSearchInput"
          />
          <button type="submit" :aria-label="$t('search.submit')">
            <v-icon size="19">mdi-magnify</v-icon>
          </button>
        </form>

        <!-- Search Suggestions Dropdown -->
        <div
          v-if="showSuggestions && (suggestions.length > 0 || recentSearches.length > 0)"
          class="search-suggestions-dropdown jarir-card"
        >
          <div v-if="suggestions.length > 0" class="suggestions-list pa-2">
            <div class="dropdown-heading text-caption font-weight-bold text-grey-darken-1 px-3 py-1">
              {{ isArabic ? 'النتائج المقترحة' : 'Suggested Results' }}
            </div>
            <div
              v-for="item in suggestions"
              :key="item.id || item.slug"
              class="suggestion-item d-flex align-center justify-space-between px-3 py-2 rounded-lg"
              @click="selectSuggestion(item)"
            >
              <div class="d-flex align-center gap-2 min-w-0">
                <v-icon size="16" color="#9E1F63">mdi-magnify</v-icon>
                <span class="suggestion-title text-truncate">{{ item.name }}</span>
              </div>
              <span v-if="item.affiliate_summary?.best_price_sar" class="suggestion-price font-weight-bold tabular-nums">
                {{ formatAffiliatePrice(item.affiliate_summary.best_price_sar) }}
              </span>
            </div>
          </div>

          <div v-else-if="recentSearches.length > 0" class="recent-searches pa-2">
            <div class="d-flex justify-space-between align-center px-3 py-1">
              <span class="dropdown-heading text-caption font-weight-bold text-grey-darken-1">
                {{ $t('search.history') }}
              </span>
              <button type="button" class="clear-history-btn text-caption" @click="clearHistory">
                {{ $t('search.clearHistory') }}
              </button>
            </div>
            <div
              v-for="term in recentSearches"
              :key="term"
              class="suggestion-item d-flex align-center gap-2 px-3 py-2 rounded-lg"
              @click="applySearchTerm(term)"
            >
              <v-icon size="16" color="#767676">mdi-history</v-icon>
              <span class="suggestion-title">{{ term }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Header Actions -->
      <div class="header-actions d-flex align-center">
        <button
          type="button"
          class="header-utility-pill d-inline-flex d-md-none align-center ga-1"
          :aria-label="isArabic ? 'Switch to English' : 'التحويل إلى العربية'"
          @click="toggleLanguage"
        >
          <span>{{ isArabic ? 'EN' : 'عربي' }}</span>
        </button>

        <router-link class="header-icon-action d-none d-sm-flex" to="/compare" id="compare-header-btn" :title="$t('nav.compare')" :aria-label="$t('nav.compare')">
          <v-badge :content="compareCount" :model-value="compareCount > 0" color="#9E1F63">
            <v-icon size="21">mdi-scale-balance</v-icon>
          </v-badge>
          <span class="action-label d-none d-xl-inline">{{ $t('nav.compare') }}</span>
        </router-link>

        <router-link class="header-icon-action" to="/wishlist" id="wishlist-header-btn" :aria-label="$t('nav.wishlist')">
          <v-badge :content="wishlistCount" :model-value="wishlistCount > 0" color="#D81B60">
            <v-icon size="21">mdi-heart-outline</v-icon>
          </v-badge>
          <span class="action-label d-none d-xl-inline">{{ isArabic ? 'المفضلة' : $t('nav.wishlist') }}</span>
        </router-link>
      </div>
    </div>
  </header>
</template>

<style scoped>
.store-header {
  background: #FFFFFF;
  border-bottom: 1px solid var(--jarir-border);
  position: sticky;
  top: 0;
  z-index: 90;
}

.header-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  min-height: 70px;
  padding-block: 10px;
}

.mobile-menu-btn {
  background: #F7F7F7;
  border: 1px solid var(--jarir-border);
  border-radius: 50%;
  cursor: pointer;
  color: var(--midad-obsidian);
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.brand-logo {
  text-decoration: none;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

.logo-img {
  height: 38px;
  width: auto;
  object-fit: contain;
}

.brand-name {
  font-size: 1.45rem;
  font-weight: 900;
  color: var(--midad-obsidian);
  line-height: 1.05;
  letter-spacing: -0.02em;
}

.brand-tagline {
  font-size: 0.7rem;
  color: var(--midad-primary);
  font-weight: 700;
}

.search-container {
  flex: 1;
  min-width: 0;
  max-width: 640px;
  position: relative;
}

.header-search {
  display: flex;
  align-items: center;
  background: #F5F5F7;
  border: 1px solid #EBEBEB;
  border-radius: 9999px;
  overflow: hidden;
  height: 44px;
  padding-inline-end: 4px;
  transition: background 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
}

.header-search:focus-within {
  background: #FFFFFF;
  border-color: var(--midad-primary);
  box-shadow: 0 0 0 3px rgba(158, 31, 99, 0.12);
}

.header-search input {
  flex: 1;
  min-width: 0;
  border: none;
  background: transparent;
  padding: 0 18px;
  font-size: 0.88rem;
  color: var(--midad-obsidian);
  outline: none;
}

.header-search button {
  background: var(--midad-obsidian);
  border: none;
  color: #FFFFFF;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  flex-shrink: 0;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.18s ease;
}

.header-search button:hover {
  background: var(--midad-primary);
}

.search-suggestions-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  background: #FFFFFF;
  z-index: 100;
  border: 1px solid var(--jarir-border);
  border-radius: 16px;
  box-shadow: var(--jarir-shadow-md);
}

.suggestion-item {
  cursor: pointer;
  transition: background 0.15s ease;
}

.suggestion-item:hover {
  background: var(--midad-primary-light);
}

.suggestion-title {
  font-size: 0.86rem;
  color: var(--midad-obsidian);
  font-weight: 600;
}

.suggestion-price {
  color: var(--midad-primary);
  font-size: 0.85rem;
  white-space: nowrap;
}

.header-actions {
  gap: 10px;
  flex-shrink: 0;
}

.header-icon-action {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  color: var(--midad-obsidian);
  padding: 7px 12px;
  border-radius: 999px;
  border: 1px solid var(--jarir-border);
  background: #FFFFFF;
  white-space: nowrap;
  transition: all 0.15s ease;
}

.header-icon-action:hover {
  border-color: var(--midad-primary);
  color: var(--midad-primary);
  background: var(--midad-primary-light);
}

.action-label {
  font-size: 0.78rem;
  font-weight: 700;
}

.header-utility-pill {
  background: #F5F5F7;
  border: 1px solid var(--jarir-border);
  color: var(--midad-obsidian);
  border-radius: 999px;
  min-height: 36px;
  padding: 4px 12px;
  font-size: 0.75rem;
  font-weight: 700;
  cursor: pointer;
}

.clear-history-btn {
  background: transparent;
  border: none;
  color: var(--midad-primary);
  cursor: pointer;
  font-weight: 700;
}

@media (max-width: 959px) {
  .header-main {
    flex-wrap: wrap;
    row-gap: 10px;
    column-gap: 10px;
    padding-block: 10px;
  }

  .search-container {
    order: 3;
    flex: 1 0 100%;
    max-width: 100%;
  }

  .header-actions {
    margin-inline-start: auto;
  }

  .header-icon-action {
    padding: 8px;
    border-radius: 50%;
  }
}
</style>
