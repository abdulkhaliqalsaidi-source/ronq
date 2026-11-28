<script setup lang="ts">
import { onMounted, watch } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { useCatalogStore } from '~/stores/catalog'
import { useWishlistStore } from '~/stores/wishlist'
import { useCompareStore } from '~/stores/compare'

const route = useRoute()
const catalogStore = useCatalogStore()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const { locale, isArabic } = useAppLocale()

useHead({
  htmlAttrs: {
    lang: () => locale.value,
    dir: () => (isArabic.value ? 'rtl' : 'ltr'),
  },
})

const isDashboardRoute = computed(() => route.path.startsWith('/dashboard'))

await useAsyncData('storefront-bootstrap', async () => {
  if (isDashboardRoute.value) return true
  await Promise.allSettled([
    catalogStore.fetchStoreSettings(),
    catalogStore.fetchCategories(),
  ])
  return true
})

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!import.meta.client || !settings) return
    const favicon = settings.favicon as string | undefined
    if (favicon) {
      let link = document.querySelector("link[rel~='icon']") as HTMLLinkElement | null
      if (!link) {
        link = document.createElement('link')
        link.rel = 'icon'
        document.head.appendChild(link)
      }
      link.href = favicon
    }
  },
  { immediate: true, deep: true }
)

onMounted(() => {
  wishlistStore.hydrate()
  compareStore.hydrate()
  if (isDashboardRoute.value) {
    void catalogStore.fetchStoreSettings()
  }
})
</script>

<template>
  <v-app class="jarir-app">
    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </v-app>
</template>

<style>
.jarir-app {
  background-color: #ffffff !important;
  font-family: var(--jarir-font, 'Tajawal', sans-serif);
}

.store-main {
  min-height: calc(100vh - 280px);
}

@media (max-width: 959px) {
  .store-main {
    padding-bottom: 68px;
  }
}

.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.15s ease;
}

.page-fade-enter-from,
.page-fade-leave-to {
  opacity: 0;
}
</style>
