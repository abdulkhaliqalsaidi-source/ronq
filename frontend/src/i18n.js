import { createI18n } from 'vue-i18n'
import ar from './locales/ar.json'
import en from './locales/en.json'

const savedLocale = localStorage.getItem('jarir_locale') || 'ar'
let vuetifyLocaleRef = null

export function bindVuetifyLocale(vuetifyInstance) {
  vuetifyLocaleRef = vuetifyInstance?.locale?.current || null
  if (vuetifyLocaleRef) {
    vuetifyLocaleRef.value = i18n.global.locale.value
  }
}

export const i18n = createI18n({
  legacy: false,
  locale: savedLocale,
  fallbackLocale: 'ar',
  messages: {
    ar,
    en,
  },
})

export function setLocale(locale) {
  i18n.global.locale.value = locale
  localStorage.setItem('jarir_locale', locale)
  if (vuetifyLocaleRef) {
    vuetifyLocaleRef.value = locale
  }
  const isRtl = locale === 'ar'
  document.documentElement.setAttribute('lang', locale)
  document.documentElement.setAttribute('dir', isRtl ? 'rtl' : 'ltr')
}

// Initial set
if (typeof document !== 'undefined') {
  setLocale(savedLocale)
}
