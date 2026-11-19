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
import { ar } from 'vuetify/locale'
import '@mdi/font/css/materialdesignicons.css'
import './styles/tokens.css'

import { i18n } from './i18n'
import router from './router'
import App from './App.vue'

const vuetify = createVuetify({
  locale: {
    locale: 'ar',
    messages: { ar },
    rtl: { ar: true },
  },
  theme: {
    defaultTheme: 'midadLight',
    themes: {
      midadLight: {
        dark: false,
        colors: {
          primary: '#0D2240',
          secondary: '#0096C7',
          surface: '#FFFFFF',
          background: '#f8fafc',
          error: '#E11D48',
          success: '#059669',
          info: '#0284C7',
          warning: '#D97706',
        }
      },
      jarirLight: {
        dark: false,
        colors: {
          primary: '#0D2240',
          secondary: '#0096C7',
          surface: '#FFFFFF',
          background: '#f8fafc',
          error: '#E11D48',
          success: '#059669',
          info: '#0284C7',
          warning: '#D97706',
        }
      }
    }
  },
  defaults: {
    VBtn: { rounded: 'xs', elevation: 0 },
    VCard: { rounded: 'xs', elevation: 0 },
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

app.mount('#app')
