<template>
  <div class="utility-bar">
    <div class="site-container utility-inner">
      <!-- Right: Country and Regional Delivery info -->
      <div class="utility-country-group d-flex align-center gap-3">
        <v-menu location="bottom end">
          <template #activator="{ props }">
            <button class="utility-btn d-flex align-center gap-1" v-bind="props">
              <span class="country-flag">{{ currentCountry.flag }}</span>
              <span class="font-weight-medium">{{ currentCountry.name }} ({{ currentCountry.currency }})</span>
              <v-icon size="14">mdi-chevron-down</v-icon>
            </button>
          </template>
          <v-list density="compact" class="country-menu py-1">
            <v-list-item
              v-for="country in countries"
              :key="country.code"
              @click="selectCountry(country)"
              :active="country.code === currentCountry.code"
              class="country-item"
            >
              <template #prepend>
                <span class="country-flag me-2">{{ country.flag }}</span>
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

        <router-link class="utility-link d-none d-md-flex align-center gap-1" to="/branches">
          <v-icon size="14">mdi-map-marker-outline</v-icon>
          <span>{{ $t('nav.branches') }}</span>
        </router-link>
      </div>

      <!-- Left: Language switcher & Service links -->
      <div class="utility-links d-flex align-center gap-4">
        <router-link to="/track" class="utility-link">
          <v-icon size="14">mdi-truck-delivery-outline</v-icon>
          <span>{{ $t('nav.trackOrder') }}</span>
        </router-link>

        <router-link to="/customer-care" class="utility-link d-none d-sm-inline">
          {{ $t('nav.customerCare') }}
        </router-link>

        <!-- Language Switcher -->
        <button
          class="utility-lang-toggle d-flex align-center gap-1"
          @click="toggleLanguage"
          :title="isArabic ? 'Switch to English' : 'التحويل إلى العربية'"
        >
          <v-icon size="14">mdi-web</v-icon>
          <span>{{ isArabic ? 'English' : 'عربي' }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { setLocale } from '@/i18n'

const { locale } = useI18n()

const isArabic = computed(() => locale.value === 'ar')

function toggleLanguage() {
  const next = isArabic.value ? 'en' : 'ar'
  setLocale(next)
}

const countries = [
  { code: 'SA', name: 'المملكة العربية السعودية', flag: '🇸🇦', currency: 'SAR' },
  { code: 'YE', name: 'اليمن', flag: '🇾🇪', currency: 'YER', phone_prefix: '+967', vat_rate: 0 },
  { code: 'AE', name: 'الإمارات العربية المتحدة', flag: '🇦🇪', currency: 'AED' },
  { code: 'KW', name: 'الكويت', flag: '🇰🇼', currency: 'KWD' },
  { code: 'QA', name: 'قطر', flag: '🇶🇦', currency: 'QAR' },
  { code: 'BH', name: 'البحرين', flag: '🇧🇭', currency: 'BHD' },
  { code: 'OM', name: 'عمان', flag: '🇴🇲', currency: 'OMR' },
]

const savedCountryCode = localStorage.getItem('jarir_country') || 'SA'
const currentCountry = ref(countries.find((c) => c.code === savedCountryCode) || countries[0])

function selectCountry(country) {
  currentCountry.value = country
  localStorage.setItem('jarir_country', country.code)
  localStorage.setItem('jarir_currency', country.currency)
}
</script>

<style scoped>
.utility-bar {
  background: #141b24;
  color: #cbd5e1;
  font-size: 0.78rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  height: 34px;
}

.utility-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  height: 100%;
}

.utility-btn {
  background: transparent;
  border: none;
  color: #e2e8f0;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 0.78rem;
  transition: background 0.15s ease;
}

.utility-btn:hover {
  background: rgba(255, 255, 255, 0.1);
}

.utility-link {
  color: #cbd5e1;
  text-decoration: none;
  transition: color 0.15s ease;
}

.utility-link:hover {
  color: #ffffff;
}

.utility-lang-toggle {
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #ffffff;
  padding: 1px 8px;
  border-radius: 12px;
  cursor: pointer;
  font-size: 0.74rem;
  font-weight: 600;
  transition: all 0.15s ease;
}

.utility-lang-toggle:hover {
  background: rgba(255, 255, 255, 0.15);
  border-color: rgba(255, 255, 255, 0.4);
}

.country-flag {
  font-size: 0.95rem;
}

.country-menu {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 4px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
  min-width: 200px;
}
</style>
