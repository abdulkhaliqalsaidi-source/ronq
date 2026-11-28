<script setup lang="ts">
import { computed, onMounted, ref, shallowRef } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { searchApi } from '~/composables/useApi'
import { useWishlistStore } from '~/stores/wishlist'
import { useCompareStore } from '~/stores/compare'
import { useCatalogStore } from '~/stores/catalog'
import type { Product } from '~/types/catalog'
import TopAnnouncementBar from './TopAnnouncementBar.vue'

defineEmits<{
  (e: 'toggle-mobile-nav'): void
}>()

const router = useRouter()
const { isArabic, t, setLocale } = useAppLocale()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const catalogStore = useCatalogStore()

const searchInputRef = ref<HTMLInputElement | null>(null)
const searchText = shallowRef('')
const showSuggestions = shallowRef(false)
const suggestions = ref<Product[]>([])
const recentSearches = ref<string[]>([])

const wishlistCount = computed(() => wishlistStore.count)
const compareCount = computed(() => compareStore.count)
const storeName = computed(() => String(catalogStore.storeSettings?.store_name || 'رَوْنَق'))
const storeTagline = computed(() => String(catalogStore.storeSettings?.tagline || 'رونقكِ بأفضل سعر'))
const displayStoreName = computed(() => (isArabic.value ? storeName.value : t('brand.name')))
const displayTagline = computed(() => (isArabic.value ? storeTagline.value : t('brand.slogan')))
const storeLogo = computed(() => String(catalogStore.storeSettings?.logo || '/assets/midad/logo-mark.svg'))

onMounted(() => {
  try {
    const parsed = JSON.parse(window.localStorage.getItem('jarir_search_history') || '[]')
    if (Array.isArray(parsed)) recentSearches.value = parsed.map(String)
  } catch {
    recentSearches.value = []
  }
})

function toggleLanguage() {
  setLocale(isArabic.value ? 'en' : 'ar')
}

function formatAffiliatePrice(price: number | string | null | undefined): string {
  return new Intl.NumberFormat(isArabic.value ? 'ar-SA' : 'en', {
    style: 'currency',
    currency: 'SAR',
    maximumFractionDigits: 2,
  }).format(Number(price))
}

let debounceTimer: ReturnType<typeof setTimeout> | null = null
function onSearchInput() {
  if (debounceTimer) clearTimeout(debounceTimer)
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
    suggestions.value = (catalogStore.products || [])
      .filter((p) => p.name.toLowerCase().includes(q.toLowerCase()))
      .slice(0, 5)
  }, 200)
}

function saveSearchTerm(term: string) {
  const current = recentSearches.value.filter((item) => item !== term)
  current.unshift(term)
  const trimmed = current.slice(0, 6)
  recentSearches.value = trimmed
  if (import.meta.client) {
    try {
      window.localStorage.setItem('jarir_search_history', JSON.stringify(trimmed))
    } catch {
      // Ignore storage quota errors
    }
  }
}

function handleSearch() {
  const query = searchText.value.trim()
  if (!query) return
  saveSearchTerm(query)
  showSuggestions.value = false
  void router.push({ path: '/category/all', query: { search: query } })
}

function selectSuggestion(item: Product) {
  saveSearchTerm(item.name)
  showSuggestions.value = false
  void router.push(`/product/${item.slug}`)
}

function applySearchTerm(term: string) {
  searchText.value = term
  handleSearch()
}

function clearHistory() {
  recentSearches.value = []
  if (import.meta.client) {
    window.localStorage.removeItem('jarir_search_history')
  }
}

function focusSearchBar() {
  if (!import.meta.client) return
  window.scrollTo({ top: 0, behavior: 'smooth' })
  searchInputRef.value?.focus()
  showSuggestions.value = true
}

defineExpose({ focusSearchBar })

interface ClickOutsideEl extends HTMLElement {
  _clickOutside?: (event: MouseEvent) => void
}

const vClickOutside = {
  mounted(el: ClickOutsideEl, binding: { value: (event: MouseEvent) => void }) {
    el._clickOutside = (event: MouseEvent) => {
      if (!(el === event.target || el.contains(event.target as Node))) {
        binding.value(event)
      }
    }
    document.addEventListener('click', el._clickOutside)
  },
  unmounted(el: ClickOutsideEl) {
    if (el._clickOutside) {
      document.removeEventListener('click', el._clickOutside)
    }
  },
}
</script>

<template>
  <header class="store-header">
    <TopAnnouncementBar />

    <div class="site-container header-main">
      <button
        type="button"
        class="mobile-menu-btn d-lg-none"
        :aria-label="$t('nav.menu')"
        @click="$emit('toggle-mobile-nav')"
      >
        <v-icon size="24">mdi-menu</v-icon>
      </button>

      <NuxtLink to="/" class="brand-logo" :aria-label="`${displayStoreName} — ${$t('nav.home')}`">
        <img :src="storeLogo" :alt="displayStoreName" class="logo-img" />
        <div class="brand-text">
          <div class="brand-name">{{ displayStoreName }}</div>
          <div class="brand-tagline d-none d-sm-block">{{ displayTagline }}</div>
        </div>
      </NuxtLink>

      <div v-click-outside="() => (showSuggestions = false)" class="search-container">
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
              <div class="d-flex align-center ga-2 min-w-0">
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
              class="suggestion-item d-flex align-center ga-2 px-3 py-2 rounded-lg"
              @click="applySearchTerm(term)"
            >
              <v-icon size="16" color="#767676">mdi-history</v-icon>
              <span class="suggestion-title">{{ term }}</span>
            </div>
          </div>
        </div>
      </div>

      <div class="header-actions d-flex align-center">
        <button
          type="button"
          class="header-utility-pill d-inline-flex d-md-none align-center ga-1"
          :aria-label="isArabic ? 'Switch to English' : 'التحويل إلى العربية'"
          @click="toggleLanguage"
        >
          <span>{{ isArabic ? 'EN' : 'عربي' }}</span>
        </button>

        <NuxtLink id="compare-header-btn" class="header-icon-action d-none d-sm-flex" to="/compare" :title="$t('nav.compare')" :aria-label="$t('nav.compare')">
          <v-badge :content="compareCount" :model-value="compareCount > 0" color="#9E1F63">
            <v-icon size="21">mdi-scale-balance</v-icon>
          </v-badge>
          <span class="action-label d-none d-xl-inline">{{ $t('nav.compare') }}</span>
        </NuxtLink>

        <NuxtLink id="wishlist-header-btn" class="header-icon-action" to="/wishlist" :aria-label="$t('nav.wishlist')">
          <v-badge :content="wishlistCount" :model-value="wishlistCount > 0" color="#D81B60">
            <v-icon size="21">mdi-heart-outline</v-icon>
          </v-badge>
          <span class="action-label d-none d-xl-inline">{{ isArabic ? 'المفضلة' : $t('nav.wishlist') }}</span>
        </NuxtLink>
      </div>
    </div>
  </header>
</template>

<style scoped>
.store-header { background: #FFFFFF; border-bottom: 1px solid var(--jarir-border); position: sticky; top: 0; z-index: 90; }
.header-main { display: flex; align-items: center; justify-content: space-between; gap: 18px; min-height: 70px; padding-block: 10px; }
.mobile-menu-btn { background: #F7F7F7; border: 1px solid var(--jarir-border); border-radius: 50%; cursor: pointer; color: var(--midad-obsidian); width: 40px; height: 40px; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; }
.brand-logo { text-decoration: none; display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
.logo-img { height: 38px; width: auto; object-fit: contain; }
.brand-name { font-size: 1.45rem; font-weight: 900; color: var(--midad-obsidian); line-height: 1.05; letter-spacing: -0.02em; }
.brand-tagline { font-size: 0.7rem; color: var(--midad-primary); font-weight: 700; }
.search-container { flex: 1; min-width: 0; max-width: 640px; position: relative; }
.header-search { display: flex; align-items: center; background: #F5F5F7; border: 1px solid #EBEBEB; border-radius: 9999px; overflow: hidden; height: 44px; padding-inline-end: 4px; transition: background 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease; }
.header-search:focus-within { background: #FFFFFF; border-color: var(--midad-primary); box-shadow: 0 0 0 3px rgba(158, 31, 99, 0.12); }
.header-search input { flex: 1; min-width: 0; border: none; background: transparent; padding: 0 18px; font-size: 0.88rem; color: var(--midad-obsidian); outline: none; }
.header-search button { background: var(--midad-obsidian); border: none; color: #FFFFFF; width: 36px; height: 36px; border-radius: 50%; flex-shrink: 0; cursor: pointer; display: flex; align-items: center; justify-content: center; transition: background 0.18s ease; }
.header-search button:hover { background: var(--midad-primary); }
.search-suggestions-dropdown { position: absolute; top: calc(100% + 6px); left: 0; right: 0; background: #FFFFFF; z-index: 100; border: 1px solid var(--jarir-border); border-radius: 16px; box-shadow: var(--jarir-shadow-md); }
.suggestion-item { cursor: pointer; transition: background 0.15s ease; }
.suggestion-item:hover { background: var(--midad-primary-light); }
.suggestion-title { font-size: 0.86rem; color: var(--midad-obsidian); font-weight: 600; }
.suggestion-price { color: var(--midad-primary); font-size: 0.85rem; white-space: nowrap; }
.header-actions { gap: 10px; flex-shrink: 0; }
.header-icon-action { display: flex; align-items: center; gap: 8px; text-decoration: none; color: var(--midad-obsidian); padding: 7px 12px; border-radius: 999px; border: 1px solid var(--jarir-border); background: #FFFFFF; white-space: nowrap; transition: all 0.15s ease; }
.header-icon-action:hover { border-color: var(--midad-primary); color: var(--midad-primary); background: var(--midad-primary-light); }
.action-label { font-size: 0.78rem; font-weight: 700; }
.header-utility-pill { background: #F5F5F7; border: 1px solid var(--jarir-border); color: var(--midad-obsidian); border-radius: 999px; min-height: 36px; padding: 4px 12px; font-size: 0.75rem; font-weight: 700; cursor: pointer; }
.clear-history-btn { background: transparent; border: none; color: var(--midad-primary); cursor: pointer; font-weight: 700; }
@media (max-width: 959px) {
  .header-main { flex-wrap: wrap; row-gap: 10px; column-gap: 10px; padding-block: 10px; }
  .search-container { order: 3; flex: 1 0 100%; max-width: 100%; }
  .header-actions { margin-inline-start: auto; }
  .header-icon-action { padding: 8px; border-radius: 50%; }
}
</style>
