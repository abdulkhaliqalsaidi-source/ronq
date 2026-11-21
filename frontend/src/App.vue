<template>
  <v-app class="jarir-app">
    <template v-if="isAdminLayout">
      <router-view />
    </template>

    <template v-else>
      <!-- Main Header (Logo, Live Search, Utility & Action buttons) -->
      <MainHeader
        @toggle-mobile-nav="mobileNavOpen = !mobileNavOpen"
        @open-mini-cart="miniCartOpen = true"
      />

      <!-- Desktop Mega Menu Navigation -->
      <MegaMenuNav />

      <!-- Mobile Navigation Drawer -->
      <MobileNavDrawer v-model="mobileNavOpen" />

      <!-- Side Mini-Cart Drawer -->
      <MiniCartDrawer v-model="miniCartOpen" />

      <!-- Main Content Area -->
      <v-main class="store-main">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </v-main>

      <!-- Site Footer with Saudi Compliance -->
      <SiteFooter />
    </template>
  </v-app>
</template>

<script setup>
import { computed, ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import MainHeader from '@/components/layout/MainHeader.vue'
import MegaMenuNav from '@/components/layout/MegaMenuNav.vue'
import MobileNavDrawer from '@/components/layout/MobileNavDrawer.vue'
import MiniCartDrawer from '@/components/layout/MiniCartDrawer.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { useCatalogStore } from '@/stores/catalog'
import { useCartStore } from '@/stores/cart'

const route = useRoute()
const catalogStore = useCatalogStore()
const cartStore = useCartStore()

const isAdminLayout = computed(() => route.meta?.layout === 'admin')
const mobileNavOpen = ref(false)
const miniCartOpen = ref(false)

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!settings) return
    if (settings.store_name) {
      document.title = settings.tagline
        ? `${settings.store_name} | ${settings.tagline}`
        : settings.store_name
    }
    if (settings.favicon) {
      let link = document.querySelector("link[rel~='icon']")
      if (!link) {
        link = document.createElement('link')
        link.rel = 'icon'
        document.head.appendChild(link)
      }
      link.href = settings.favicon
    }
  },
  { immediate: true, deep: true }
)

onMounted(async () => {
  // Pre-load store configuration and categories
  await Promise.allSettled([
    catalogStore.fetchStoreSettings(),
    catalogStore.fetchCategories(),
  ])
})
</script>

<style>
.jarir-app {
  background-color: var(--jarir-bg, #f8fafc) !important;
  font-family: var(--jarir-font, 'Tajawal', sans-serif);
}

.store-main {
  min-height: calc(100vh - 280px);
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
