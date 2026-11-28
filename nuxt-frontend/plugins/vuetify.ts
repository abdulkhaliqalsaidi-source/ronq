import { computed } from 'vue'
import { createVuetify } from 'vuetify'
import { aliases, mdi } from 'vuetify/iconsets/mdi'

export default defineNuxtPlugin((nuxtApp) => {
  const localeCookie = useCookie<'ar' | 'en'>('jarir_locale', {
    default: () => 'ar',
    sameSite: 'lax',
    path: '/',
  })

  const initialLocale = localeCookie.value === 'en' ? 'en' : 'ar'

  const vuetify = createVuetify({
    ssr: true,
    icons: {
      defaultSet: 'mdi',
      aliases,
      sets: { mdi },
    },
    locale: {
      locale: initialLocale,
      fallback: 'ar',
      rtl: {
        ar: true,
        en: false,
      },
    },
    theme: {
      defaultTheme: 'rawnaqTheme',
      themes: {
        rawnaqTheme: {
          dark: false,
          colors: {
            primary: '#9E1F63',
            secondary: '#181818',
            surface: '#FFFFFF',
            background: '#FFFFFF',
            error: '#C0392B',
            success: '#0E8A47',
            warning: '#B45309',
            info: '#2563EB',
            'on-primary': '#FFFFFF',
            'on-secondary': '#FFFFFF',
            'on-surface': '#181818',
            'on-background': '#181818',
          },
        },
      },
    },
  })

  nuxtApp.vueApp.use(vuetify)

  return {
    provide: {
      vuetify,
      isRtl: computed(() => localeCookie.value !== 'en'),
    },
  }
})
