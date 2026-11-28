/**
 * main.js — Application entry point
 *
 * Configured with:
 * - Vue i18n (Arabic default, English toggle, RTL/LTR switching)
 * - TanStack Vue Query (caching, deduplication, background sync)
 * - Vuetify (Jarir retail sharp theme)
 * - Pinia stores
 * - Vue Router
 */
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { VueQueryPlugin, QueryClient } from '@tanstack/vue-query'

// Vuetify & Global Styles
import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import { ar, en } from 'vuetify/locale'
import '@mdi/font/css/materialdesignicons.css'
import './styles/tokens.css'

import { i18n, bindVuetifyLocale } from './i18n'
import router from './router'
import App from './App.vue'

const savedLocale = localStorage.getItem('jarir_locale') || 'ar'

const vuetify = createVuetify({
  locale: {
    locale: savedLocale,
    fallback: 'ar',
    messages: { ar, en },
    rtl: { ar: true, en: false },
  },
  theme: {
    defaultTheme: 'midadLight',
    themes: {
      midadLight: {
        dark: false,
        colors: {
          primary: '#9E1F63',    // Nice One Berry-Rose
          secondary: '#181818',  // Obsidian Charcoal
          surface: '#FFFFFF',
          background: '#FFFFFF',
          error: '#C0392B',
          success: '#0E8A47',
          info: '#9E1F63',
          warning: '#B45309',
        }
      },
      jarirLight: {
        dark: false,
        colors: {
          primary: '#9E1F63',
          secondary: '#181818',
          surface: '#FFFFFF',
          background: '#FFFFFF',
          error: '#C0392B',
          success: '#0E8A47',
          info: '#9E1F63',
          warning: '#B45309',
        }
      }
    }
  },
  defaults: {
    VBtn: { rounded: 'lg', elevation: 0 },
    VCard: { rounded: 'lg', elevation: 0 },
    VTextField: { variant: 'outlined', density: 'comfortable' },
    VSelect: { variant: 'outlined', density: 'comfortable' },
  }
})

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60 * 5, // 5 minutes
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

const app = createApp(App)

app.use(createPinia())
app.use(i18n)
app.use(VueQueryPlugin, { queryClient })
app.use(router)
app.use(vuetify)
bindVuetifyLocale(vuetify)

app.mount('#app')
