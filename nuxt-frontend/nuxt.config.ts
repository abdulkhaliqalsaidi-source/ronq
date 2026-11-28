import vuetify from 'vite-plugin-vuetify'

export default defineNuxtConfig({
  compatibilityDate: '2025-05-15',
  devtools: { enabled: false },

  modules: ['@pinia/nuxt'],

  typescript: {
    strict: true,
    typeCheck: false,
  },

  ssr: true,

  runtimeConfig: {
    apiBaseInternal:
      process.env.NUXT_API_BASE_INTERNAL ||
      (process.env.BACKEND_HOSTPORT
        ? `http://${process.env.BACKEND_HOSTPORT}/api/v1`
        : process.env.BACKEND_PUBLIC_HOST
          ? `https://${process.env.BACKEND_PUBLIC_HOST}/api/v1`
          : 'http://127.0.0.1:8000/api/v1'),
    public: {
      apiBase: process.env.NUXT_PUBLIC_API_BASE || '/api/v1',
      siteUrl:
        process.env.NUXT_PUBLIC_SITE_URL ||
        (process.env.RENDER_EXTERNAL_HOSTNAME ? `https://${process.env.RENDER_EXTERNAL_HOSTNAME}` : 'http://localhost:3000'),
      siteName: process.env.NUXT_PUBLIC_SITE_NAME || 'رَوْنَق — Rawnaq Beauty',
    },
  },

  css: [
    '@mdi/font/css/materialdesignicons.css',
    'vuetify/styles',
    '~/assets/styles/tokens.css',
  ],

  build: {
    transpile: ['vuetify'],
  },

  vite: {
    define: {
      'process.env.DEBUG': false,
    },
    plugins: [
      vuetify({ autoImport: true }),
    ],
  },

  routeRules: {
    // Public catalog & editorial routes rendered with SSR
    '/': { ssr: true },
    '/category/**': { ssr: true },
    '/brand/**': { ssr: true },
    '/product/**': { ssr: true },
    '/blog': { ssr: true },
    '/blog/**': { ssr: true },

    // Hybrid cached CMS / Landing pages (SSR + SWR)
    '/pages/**': { swr: 300 },
    '/landing/**': { swr: 300 },

    // Static editorial pages eligible for SSG prerendering
    '/about': { prerender: true },
    '/customer-care': { prerender: true },
    '/affiliate-disclosure': { prerender: true },

    // User client tools & Admin dashboard (CSR only, non-indexed)
    '/compare': { ssr: false },
    '/wishlist': { ssr: false },
    '/dashboard': { ssr: false },
    '/dashboard/**': { ssr: false },
  },

  app: {
    head: {
      charset: 'utf-8',
      viewport: 'width=device-width, initial-scale=1',
      link: [
        { rel: 'icon', type: 'image/x-icon', href: '/favicon.ico' },
        { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' },
        { rel: 'preconnect', href: 'https://fonts.googleapis.com' },
        { rel: 'preconnect', href: 'https://fonts.gstatic.com', crossorigin: '' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800;900&display=swap',
        },
      ],
    },
  },
})
