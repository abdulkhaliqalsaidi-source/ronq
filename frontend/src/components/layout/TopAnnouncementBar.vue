<script setup>
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { setLocale } from '@/i18n'
import { useCatalogStore } from '@/stores/catalog'

const { locale } = useI18n()
const catalogStore = useCatalogStore()
const isArabic = computed(() => locale.value === 'ar')

function toggleLanguage() {
  setLocale(isArabic.value ? 'en' : 'ar')
}

const countries = [
  { code: 'SA', name: 'المملكة العربية السعودية', flag: '🇸🇦', currency: 'SAR' },
  { code: 'AE', name: 'الإمارات العربية المتحدة', flag: '🇦🇪', currency: 'AED' },
  { code: 'KW', name: 'الكويت', flag: '🇰🇼', currency: 'KWD' },
  { code: 'QA', name: 'قطر', flag: '🇶🇦', currency: 'QAR' },
  { code: 'BH', name: 'البحرين', flag: '🇧🇭', currency: 'BHD' },
  { code: 'OM', name: 'سلطنة عُمان', flag: '🇴🇲', currency: 'OMR' },
]

const operatingCountry = computed(() => catalogStore.storeSettings?.operating_country || 'ALL')
const isSingleCountryMode = computed(() => operatingCountry.value === 'YE' || operatingCountry.value === 'SA')
const savedCountryCode = localStorage.getItem('jarir_country') || 'SA'
const currentCountry = ref(countries.find((c) => c.code === savedCountryCode) || countries[0])

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!settings) return
    if (settings.operating_country === 'SA') {
      const locked = countries[0]
      currentCountry.value = { ...locked, currency: settings.currency || locked.currency }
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
</script>

<template>
  <div class="announcement-bar">
    <div class="site-container announcement-inner">
      <div class="announcement-promo">
        <span class="promo-dot" aria-hidden="true" />
        <span class="promo-copy">
          {{ isArabic ? 'قارني أحدث عروض الجمال والعطور بين متاجر السعودية والخليج بأقل سعر متاح' : 'Compare top beauty, perfume & skincare offers across Saudi & GCC retailers' }}
        </span>
        <router-link to="/affiliate-disclosure" class="promo-link d-none d-sm-inline">
          {{ $t('affiliate.learnMore') }}
        </router-link>
      </div>

      <div class="announcement-utils d-none d-md-flex align-center ga-4">
        <router-link to="/customer-care" class="util-link">{{ $t('nav.customerCare') }}</router-link>
        <router-link to="/about" class="util-link">{{ $t('nav.about') }}</router-link>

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
  background: #141414;
  color: #FFFFFF;
  font-size: 0.75rem;
  border-bottom: 1px solid #262626;
}

.announcement-inner {
  min-height: 34px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-block: 5px;
}

.announcement-promo {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.promo-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #D81B60;
  flex-shrink: 0;
}

.promo-copy {
  color: #F5F5F5;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.promo-link {
  color: #F4C8DA;
  font-weight: 700;
  text-decoration: underline;
  white-space: nowrap;
}

.util-link,
.util-btn,
.util-country,
.lang-btn {
  color: #D4D4D4;
  text-decoration: none;
  font-weight: 600;
  background: transparent;
  border: none;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0;
  white-space: nowrap;
  transition: color 0.15s ease;
}

.util-link:hover,
.util-btn:hover,
.lang-btn:hover {
  color: #FFFFFF;
}

.lang-btn {
  border-inline-start: 1px solid #333333;
  padding-inline-start: 10px;
  color: #FFFFFF;
}

@media (max-width: 959px) {
  .announcement-inner {
    justify-content: center;
  }
  .promo-copy {
    font-size: 0.72rem;
  }
}
</style>
