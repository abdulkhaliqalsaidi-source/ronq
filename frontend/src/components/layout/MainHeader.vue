<template>
  <header class="store-header">
    <div class="site-container header-main">
      <!-- Mobile menu button -->
      <button
        class="mobile-menu-btn d-lg-none"
        @click="$emit('toggle-mobile-nav')"
        aria-label="القائمة الرئيسية"
      >
        <v-icon size="26">mdi-menu</v-icon>
      </button>

      <!-- Brand Logo -->
      <router-link to="/" class="brand-logo" :aria-label="`${storeName} — الرئيسية`">
        <div class="d-flex align-center gap-2">
          <img :src="storeLogo" :alt="storeName" class="logo-img" />
          <div class="brand-text d-none d-sm-block">
            <div class="brand-name font-weight-black">{{ storeName }}</div>
            <div class="brand-tagline">{{ storeTagline }}</div>
          </div>
        </div>
      </router-link>

      <!-- Search Bar -->
      <div class="search-container">
        <form class="header-search" role="search" @submit.prevent="handleSearch">
          <input
            v-model="searchText"
            type="search"
            :placeholder="$t('search.placeholder')"
            aria-label="ابحث في منتجات مِداد"
            @focus="showSuggestions = true"
            @input="onSearchInput"
          />
          <button type="submit" aria-label="بحث">
            <v-icon size="20">mdi-magnify</v-icon>
          </button>
        </form>

        <!-- Search Suggestions Dropdown -->
        <div
          v-if="showSuggestions && (suggestions.length > 0 || recentSearches.length > 0)"
          class="search-suggestions-dropdown jarir-card"
          v-click-outside="() => showSuggestions = false"
        >
          <!-- Suggestions -->
          <div v-if="suggestions.length > 0" class="suggestions-list pa-2">
            <div class="dropdown-heading text-caption font-weight-bold text-grey-darken-1 px-3 py-1">
              النتائج المقترحة
            </div>
            <div
              v-for="item in suggestions"
              :key="item.id || item.slug"
              class="suggestion-item d-flex align-center justify-space-between px-3 py-2 rounded-xs"
              @click="selectSuggestion(item)"
            >
              <div class="d-flex align-center gap-2">
                <v-icon size="16" color="#9ca3af">mdi-magnify</v-icon>
                <span class="suggestion-title">{{ item.name }}</span>
              </div>
              <span v-if="item.price" class="suggestion-price font-weight-bold text-jarir-red">
                {{ formatPrice(item.price) }}
              </span>
            </div>
          </div>

          <!-- Recent searches -->
          <div v-else-if="recentSearches.length > 0" class="recent-searches pa-2">
            <div class="d-flex justify-space-between align-center px-3 py-1">
              <span class="dropdown-heading text-caption font-weight-bold text-grey-darken-1">
                {{ $t('search.history') }}
              </span>
              <button class="clear-history-btn text-caption text-grey" @click="clearHistory">
                {{ $t('search.clearHistory') }}
              </button>
            </div>
            <div
              v-for="term in recentSearches"
              :key="term"
              class="suggestion-item d-flex align-center gap-2 px-3 py-2 rounded-xs"
              @click="applySearchTerm(term)"
            >
              <v-icon size="16" color="#9ca3af">mdi-history</v-icon>
              <span>{{ term }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Utility Links & Controls (moved from TopUtilityBar) + Header actions -->
      <div class="header-actions d-flex align-center gap-1 gap-sm-2">
        <!-- Quick Service Links (Desktop) -->
        <router-link class="header-action d-none d-lg-flex" to="/track" :title="$t('nav.trackOrder')">
          <v-icon size="20">mdi-truck-delivery-outline</v-icon>
          <span class="action-label">{{ $t('nav.trackOrder') }}</span>
        </router-link>

        <router-link class="header-action d-none d-lg-flex" to="/customer-care" :title="$t('nav.customerCare')">
          <v-icon size="20">mdi-headset</v-icon>
          <span class="action-label">{{ $t('nav.customerCare') }}</span>
        </router-link>

        <!-- Country Selector -->
        <div
          v-if="isSingleCountryMode"
          class="header-utility-pill d-none d-sm-inline-flex align-center ga-1"
          :title="`${currentCountry.name} (${currentCountry.currency})`"
        >
          <span>{{ currentCountry.flag }}</span>
          <span>{{ currentCountry.currency }}</span>
        </div>

        <v-menu v-else location="bottom end">
          <template #activator="{ props }">
            <button
              class="header-utility-pill d-none d-sm-inline-flex align-center ga-1"
              v-bind="props"
              :title="`${currentCountry.name} (${currentCountry.currency})`"
            >
              <span>{{ currentCountry.flag }}</span>
              <span>{{ currentCountry.currency }}</span>
              <v-icon size="14">mdi-chevron-down</v-icon>
            </button>
          </template>
          <v-list density="compact" class="py-1">
            <v-list-item
              v-for="country in countries"
              :key="country.code"
              :active="country.code === currentCountry.code"
              @click="selectCountry(country)"
            >
              <template #prepend>
                <span class="me-2">{{ country.flag }}</span>
              </template>
              <v-list-item-title class="text-caption font-weight-bold">
                {{ country.name }}
              </v-list-item-title>
              <template #append>
                <span class="text-caption text-grey-darken-1">{{ country.currency }}</span>
              </template>
            </v-list-item>
          </v-list>
        </v-menu>

        <!-- Language Switcher -->
        <button
          class="header-utility-pill d-inline-flex align-center ga-1"
          :title="isArabic ? 'Switch to English' : 'التحويل إلى العربية'"
          @click="toggleLanguage"
        >
          <v-icon size="14">mdi-web</v-icon>
          <span>{{ isArabic ? 'EN' : 'عربي' }}</span>
        </button>

        <span class="header-divider d-none d-lg-inline-block" aria-hidden="true" />

        <!-- Account -->
        <router-link class="header-action" to="/account" id="account-header-btn">
          <v-icon size="22">mdi-account-outline</v-icon>
          <span class="action-label d-none d-md-inline">{{ userName || $t('nav.account') }}</span>
        </router-link>

        <!-- Compare -->
        <router-link class="header-action" to="/compare" id="compare-header-btn" title="مقارنة المنتجات">
          <v-badge :content="compareCount" :model-value="compareCount > 0" color="#1A2330">
            <v-icon size="22">mdi-scale-balance</v-icon>
          </v-badge>
          <span class="action-label d-none d-md-inline">المقارنة</span>
        </router-link>

        <!-- Wishlist -->
        <router-link class="header-action" to="/wishlist" id="wishlist-header-btn">
          <v-badge :content="wishlistCount" :model-value="wishlistCount > 0" color="#D4070E">
            <v-icon size="22">mdi-heart-outline</v-icon>
          </v-badge>
          <span class="action-label d-none d-md-inline">{{ $t('nav.wishlist') }}</span>
        </router-link>

        <!-- Notification Bell Menu -->
        <v-menu v-model="showNotifications" :close-on-content-click="false" location="bottom end">
          <template #activator="{ props }">
            <button class="header-action notification-bell-btn" v-bind="props" id="notifications-header-btn" title="الإشعارات والتنبيهات">
              <v-badge :content="unreadNotificationsCount" :model-value="unreadNotificationsCount > 0" color="#D4070E">
                <v-icon size="22">mdi-bell-outline</v-icon>
              </v-badge>
              <span class="action-label d-none d-md-inline">الإشعارات</span>
            </button>
          </template>

          <div class="notifications-dropdown bg-white border pa-3 elevation-4" style="width: 320px;">
            <div class="d-flex justify-space-between align-center pb-2 border-b mb-2">
              <span class="text-subtitle-2 font-weight-black text-navy">التنبيهات والإشعارات</span>
              <span v-if="unreadNotificationsCount" class="text-caption text-jarir-red font-weight-bold">
                {{ unreadNotificationsCount }} جديد
              </span>
            </div>

            <div class="push-toggle-row d-flex align-center justify-space-between pa-2 bg-grey-lighten-5 border mb-3 rounded-0">
              <span class="text-caption font-weight-bold text-navy">إشعارات المتصفح الفورية</span>
              <v-btn
                size="x-small"
                :color="pushEnabled ? '#059669' : '#D4070E'"
                class="text-white font-weight-bold rounded-0"
                @click="toggleWebPush"
              >
                {{ pushEnabled ? 'مفعّلة' : 'تفعيل' }}
              </v-btn>
            </div>

            <div class="notification-items-list" style="max-height: 240px; overflow-y: auto;">
              <div
                v-for="item in mockNotifications"
                :key="item.id"
                class="notification-item pa-2 border-b mb-1 cursor-pointer"
                :class="{ 'bg-red-lighten-5': !item.read }"
                @click="item.read = true"
              >
                <div class="d-flex align-center gap-2 mb-1">
                  <v-icon size="16" :color="item.color">{{ item.icon }}</v-icon>
                  <strong class="text-caption text-navy">{{ item.title }}</strong>
                </div>
                <p class="text-caption text-grey-darken-1 mb-0">{{ item.body }}</p>
                <span class="text-caption text-grey font-mono" style="font-size: 10px;">{{ item.time }}</span>
              </div>
            </div>
          </div>
        </v-menu>

        <!-- Cart (triggers mini-cart drawer) -->
        <button class="header-action cart-action-btn" @click="$emit('open-mini-cart')" id="cart-header-btn">
          <v-badge :content="cartItemCount" :model-value="cartItemCount > 0" color="#D4070E">
            <v-icon size="24">mdi-cart-outline</v-icon>
          </v-badge>
          <span class="action-label d-none d-md-inline">{{ $t('nav.cart') }}</span>
        </button>
      </div>
    </div>
  </header>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { setLocale } from '@/i18n'
import { useCartStore } from '@/stores/cart'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'
import { searchApi } from '@/api'

defineEmits(['toggle-mobile-nav', 'open-mini-cart'])

const router = useRouter()
const { locale } = useI18n()
const cartStore = useCartStore()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const catalogStore = useCatalogStore()

const isArabic = computed(() => locale.value === 'ar')

function toggleLanguage() {
  setLocale(isArabic.value ? 'en' : 'ar')
}

const countries = [
  { code: 'SA', name: 'المملكة العربية السعودية', flag: '🇸🇦', currency: 'SAR' },
  { code: 'YE', name: 'اليمن', flag: '🇾🇪', currency: 'YER', phone_prefix: '+967', vat_rate: 0 },
]

const operatingCountry = computed(() => catalogStore.storeSettings?.operating_country || 'ALL')
const isSingleCountryMode = computed(() => operatingCountry.value === 'YE' || operatingCountry.value === 'SA')
const savedCountryCode = localStorage.getItem('jarir_country') || 'SA'
const currentCountry = ref(countries.find((c) => c.code === savedCountryCode) || countries[0])

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!settings) return
    if (settings.operating_country === 'YE' || settings.operating_country === 'SA') {
      const locked = countries.find((c) => c.code === settings.operating_country)
      if (locked) {
        currentCountry.value = {
          ...locked,
          currency: settings.currency || locked.currency,
        }
        localStorage.setItem('jarir_country', locked.code)
        localStorage.setItem('jarir_currency', settings.currency || locked.currency)
      }
    }
  },
  { immediate: true, deep: true }
)

function selectCountry(country) {
  if (isSingleCountryMode.value) return
  currentCountry.value = country
  localStorage.setItem('jarir_country', country.code)
  localStorage.setItem('jarir_currency', country.currency)
}

const searchText = ref('')
const showSuggestions = ref(false)
const suggestions = ref([])
const recentSearches = ref(JSON.parse(localStorage.getItem('jarir_search_history') || '[]'))
const userName = ref(localStorage.getItem('jarir_user_name') || '')

const cartItemCount = computed(() => cartStore.totalItems)
const wishlistCount = computed(() => wishlistStore.count)
const compareCount = computed(() => compareStore.count)
const storeName = computed(() => catalogStore.storeSettings?.store_name || 'مِداد')
const storeTagline = computed(() => catalogStore.storeSettings?.tagline || 'منبع المعرفة والتقنية')
const storeLogo = computed(() => catalogStore.storeSettings?.logo || '/assets/midad/logo-mark.svg')

// Notifications & Web Push
const showNotifications = ref(false)
const pushEnabled = ref(false)
const mockNotifications = ref([
  {
    id: 1,
    title: 'تخفيضات الكتب والقرطاسية',
    body: 'استفد من خصم 10% ببطاقة خصم مداد على جميع الروايات العربية والإنجليزية.',
    icon: 'mdi-book-open-page-variant',
    color: '#D4070E',
    time: 'منذ ساعتين',
    read: false,
  },
  {
    id: 2,
    title: 'عرض استبدال الأجهزة (Trade-In)',
    body: 'قسائم إضافية بقيمة تصل إلى 300 ريال عند استبدال هاتفك القديم عبر متجرنا.',
    icon: 'mdi-swap-horizontal-bold',
    color: '#1A2330',
    time: 'اليوم',
    read: false,
  },
  {
    id: 3,
    title: 'تأكيد شحنة مداد إكسبريس',
    body: 'طلبك برقم JR-682144 تم تجهيزه ومتاح للاستلام بالمعرض.',
    icon: 'mdi-truck-check-outline',
    color: '#059669',
    time: 'أمس',
    read: true,
  },
])

const unreadNotificationsCount = computed(() => {
  return mockNotifications.value.filter((n) => !n.read).length
})

function toggleWebPush() {
  if (typeof window !== 'undefined' && 'Notification' in window) {
    if (Notification.permission === 'granted') {
      pushEnabled.value = !pushEnabled.value
    } else {
      Notification.requestPermission().then((perm) => {
        pushEnabled.value = perm === 'granted'
      })
    }
  } else {
    pushEnabled.value = !pushEnabled.value
  }
}

function formatPrice(price) {
  return formatCurrency(price, catalogStore.storeSettings?.currency)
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
  const current = recentSearches.value.filter((t) => t !== term)
  current.unshift(term)
  const trimmed = current.slice(0, 6)
  recentSearches.value = trimmed
  localStorage.setItem('jarir_search_history', JSON.stringify(trimmed))
}

function clearHistory() {
  recentSearches.value = []
  localStorage.removeItem('jarir_search_history')
}

// Click outside directive helper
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

<style scoped>
.store-header {
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
  position: sticky;
  top: 0;
  z-index: 90;
}

.header-main {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  height: 68px;
}

.mobile-menu-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  color: #1A2330;
  padding: 4px;
}

.brand-logo {
  text-decoration: none;
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.brand-logo > div {
  gap: 8px;
}

.logo-img {
  height: 38px;
  width: auto;
  max-width: 140px;
  object-fit: contain;
}

.brand-name {
  font-size: 1.35rem;
  color: #0D2240;
  line-height: 1.1;
}

.brand-tagline {
  font-size: 0.68rem;
  color: #0096C7;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.search-container {
  flex: 1;
  min-width: 180px;
  max-width: 440px;
  position: relative;
}

.header-search {
  display: flex;
  align-items: center;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  overflow: hidden;
  height: 42px;
  transition: all 0.15s ease;
}

.header-search:focus-within {
  background: #ffffff;
  border-color: #D4070E;
  box-shadow: 0 0 0 2px rgba(212, 7, 14, 0.15);
}

.header-search input {
  flex: 1;
  border: none;
  background: transparent;
  padding: 0 14px;
  font-size: 0.9rem;
  color: #1A2330;
  outline: none;
}

.header-search button {
  background: #D4070E;
  border: none;
  color: #ffffff;
  width: 44px;
  height: 100%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background 0.15s ease;
}

.header-search button:hover {
  background: #b5060c;
}

.search-suggestions-dropdown {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  right: 0;
  background: #ffffff;
  z-index: 100;
  border: 1px solid #e5e7eb;
  border-radius: 4px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1);
}

.suggestion-item {
  cursor: pointer;
  transition: background 0.15s ease;
}

.suggestion-item:hover {
  background: #f8fafc;
}

.suggestion-title {
  font-size: 0.88rem;
  color: #1A2330;
}

.header-actions {
  gap: 8px;
  flex-shrink: 0;
}

.header-action,
.cart-action-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-decoration: none;
  color: #1A2330;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  white-space: nowrap;
  transition: color 0.15s ease, background 0.15s ease;
}

.header-action:hover,
.cart-action-btn:hover {
  color: #0096C7;
  background: #f0f7ff;
}

.action-label {
  font-size: 0.72rem;
  font-weight: 700;
  margin-top: 2px;
}

.text-jarir-red {
  color: #0096C7 !important;
}

.clear-history-btn {
  background: transparent;
  border: none;
  cursor: pointer;
}
.clear-history-btn:hover {
  color: #0096C7 !important;
}

.header-utility-pill {
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  color: #1A2330;
  border-radius: 9999px;
  padding: 4px 10px;
  font-size: 0.74rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
}

.header-utility-pill:hover {
  background: #f0f7ff;
  border-color: #0096C7;
  color: #0096C7;
}

.header-divider {
  width: 1px;
  height: 28px;
  background: #e2e8f0;
  margin-inline: 2px;
}
</style>
