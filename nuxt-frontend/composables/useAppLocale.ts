import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

export function useAppLocale() {
  const localeCookie = useCookie<'ar' | 'en'>('jarir_locale', {
    default: () => 'ar',
    sameSite: 'lax',
    path: '/',
  })
  const nuxtApp = useNuxtApp()
  const { locale, t } = useI18n()

  const isArabic = computed(() => (localeCookie.value || locale.value || 'ar') !== 'en')

  function setLocale(next: 'ar' | 'en') {
    const normalized: 'ar' | 'en' = next === 'en' ? 'en' : 'ar'
    localeCookie.value = normalized
    locale.value = normalized

    const vuetify = nuxtApp.$vuetify as { locale?: { current?: { value: string } } } | undefined
    if (vuetify?.locale?.current) {
      vuetify.locale.current.value = normalized
    }

    if (import.meta.client) {
      try {
        window.localStorage.setItem('jarir_locale', normalized)
      } catch {
        // Ignore storage errors
      }
      document.documentElement.lang = normalized
      document.documentElement.dir = normalized === 'ar' ? 'rtl' : 'ltr'
    }
  }

  return {
    locale: computed(() => localeCookie.value || 'ar'),
    isArabic,
    t,
    setLocale,
  }
}
