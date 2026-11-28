<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { useCatalogStore } from '~/stores/catalog'

const { isArabic, setLocale } = useAppLocale()
const catalogStore = useCatalogStore()

function toggleLanguage() {
  setLocale(isArabic.value ? 'en' : 'ar')
}

interface CountryEntry {
  code: string
  name: string
  flag: string
  currency: string
}

const countries: CountryEntry[] = [
  { code: 'SA', name: 'المملكة العربية السعودية', flag: '🇸🇦', currency: 'SAR' },
  { code: 'AE', name: 'الإمارات العربية المتحدة', flag: '🇦🇪', currency: 'AED' },
  { code: 'KW', name: 'الكويت', flag: '🇰🇼', currency: 'KWD' },
  { code: 'QA', name: 'قطر', flag: '🇶🇦', currency: 'QAR' },
  { code: 'BH', name: 'البحرين', flag: '🇧🇭', currency: 'BHD' },
  { code: 'OM', name: 'سلطنة عُمان', flag: '🇴🇲', currency: 'OMR' },
]

const countryCookie = useCookie<string>('jarir_country', { default: () => 'SA', path: '/' })
const operatingCountry = computed(() => String(catalogStore.storeSettings?.operating_country || 'ALL'))
const isSingleCountryMode = computed(() => operatingCountry.value === 'YE' || operatingCountry.value === 'SA')
const currentCountry = ref<CountryEntry>(
  countries.find((c) => c.code === countryCookie.value) || countries[0]
)

onMounted(() => {
  try {
    const saved = window.localStorage.getItem('jarir_country')
    if (saved) {
      const matched = countries.find((c) => c.code === saved)
      if (matched) currentCountry.value = matched
    }
  } catch {
    // Ignore storage restriction
  }
})

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!settings) return
    if (settings.operating_country === 'SA') {
      const locked = countries[0]
      currentCountry.value = { ...locked, currency: String(settings.currency || locked.currency) }
    }
  },
  { immediate: true, deep: true }
)

function selectCountry(country: CountryEntry) {
  if (isSingleCountryMode.value) return
  currentCountry.value = country
  countryCookie.value = country.code
  if (import.meta.client) {
    try {
      window.localStorage.setItem('jarir_country', country.code)
      window.localStorage.setItem('jarir_currency', country.currency)
    } catch {
      // Ignore storage error
    }
  }
}
</script>

<template>
  <div class="announcement-bar">
    <div class="site-container announcement-inner">
      <div class="announcement-promo">
        <span class="promo-dot" aria-hidden="true" />
        <span class="promo-copy">
          {{ isArabic ? 'قارني أحدث عروض الجمال والعطور بين متاجر السعودية والخليج بأقل سعر متاح' : 'Compare top beauty, perfume & skincare offers across Saudi & GCC retailers' }}
        </span>
        <NuxtLink to="/affiliate-disclosure" class="promo-link d-none d-sm-inline">
          {{ $t('affiliate.learnMore') }}
        </NuxtLink>
      </div>

      <div class="announcement-utils d-none d-md-flex align-center ga-4">
        <NuxtLink to="/customer-care" class="util-link">{{ $t('nav.customerCare') }}</NuxtLink>
        <NuxtLink to="/about" class="util-link">{{ $t('nav.about') }}</NuxtLink>

        <div v-if="isSingleCountryMode" class="util-country">
          <span>{{ currentCountry.flag }}</span>
          <span>{{ currentCountry.currency }}</span>
        </div>
        <v-menu v-else location="bottom end">
          <template #activator="{ props }">
            <button type="button" class="util-btn" v-bind="props" :aria-label="currentCountry.name">
              <span>{{ currentCountry.flag }}</span>
              <span>{{ currentCountry.currency }}</span>
              <v-icon size="13">mdi-chevron-down</v-icon>
            </button>
          </template>
          <v-list density="compact" class="py-1">
            <v-list-item
              v-for="country in countries"
              :key="country.code"
              :active="country.code === currentCountry.code"
              @click="selectCountry(country)"
            >
              <template #prepend><span class="me-2">{{ country.flag }}</span></template>
              <v-list-item-title class="text-caption font-weight-bold">{{ country.name }}</v-list-item-title>
              <template #append><span class="text-caption text-grey-darken-1">{{ country.currency }}</span></template>
            </v-list-item>
          </v-list>
        </v-menu>

        <button type="button" class="lang-btn" @click="toggleLanguage">
          {{ isArabic ? 'English' : 'العربية' }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.announcement-bar {
  background: var(--midad-obsidian, #181818);
  color: rgba(255, 255, 255, 0.9);
  font-size: 0.78rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.announcement-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: 36px;
  gap: 12px;
}

.announcement-promo {
  display: flex;
  align-items: center;
  gap: 8px;
}

.promo-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #F4C8DA;
  flex-shrink: 0;
}

.promo-link {
  color: #F4C8DA;
  font-weight: 700;
  text-decoration: underline;
}

.util-link,
.util-btn,
.lang-btn,
.util-country {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: rgba(255, 255, 255, 0.88);
  text-decoration: none;
  background: transparent;
  border: none;
  font-size: 0.76rem;
  font-weight: 600;
  cursor: pointer;
}

.lang-btn {
  border: 1px solid rgba(255, 255, 255, 0.25);
  border-radius: 999px;
  padding: 2px 10px;
}
</style>
