import { createI18n } from 'vue-i18n'
import ar from '~/locales/ar.json'
import en from '~/locales/en.json'

export default defineNuxtPlugin((nuxtApp) => {
  const localeCookie = useCookie<'ar' | 'en'>('jarir_locale', {
    default: () => 'ar',
    sameSite: 'lax',
    path: '/',
  })

  const initialLocale: 'ar' | 'en' = localeCookie.value === 'en' ? 'en' : 'ar'

  const i18n = createI18n({
    legacy: false,
    globalInjection: true,
    locale: initialLocale,
    fallbackLocale: 'ar',
    messages: { ar, en },
  })

  nuxtApp.vueApp.use(i18n)

  if (import.meta.client) {
    try {
      const legacySaved = window.localStorage.getItem('jarir_locale')
      if ((legacySaved === 'ar' || legacySaved === 'en') && legacySaved !== initialLocale) {
        localeCookie.value = legacySaved
        i18n.global.locale.value = legacySaved
      }
    } catch {
      // Ignore storage access restrictions
    }
  }

  return {
    provide: {
      i18n,
    },
  }
})
