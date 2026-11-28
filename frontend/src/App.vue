<script setup>
import { computed, shallowRef, ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import MainHeader from '@/components/layout/MainHeader.vue'
import MegaMenuNav from '@/components/layout/MegaMenuNav.vue'
import MobileNavDrawer from '@/components/layout/MobileNavDrawer.vue'
import MobileBottomNav from '@/components/layout/MobileBottomNav.vue'
import SiteFooter from '@/components/layout/SiteFooter.vue'
import { useCatalogStore } from '@/stores/catalog'

const route = useRoute()
const catalogStore = useCatalogStore()

const isAdminLayout = computed(() => route.meta?.layout === 'admin')
const mobileNavOpen = shallowRef(false)
const headerRef = ref(null)

function handleFocusSearch() {
  headerRef.value?.focusSearchBar?.()
}

watch(
  () => catalogStore.storeSettings,
  (settings) => {
    if (!settings) return
    if (settings.store_name && route.name === 'home' && !document.title.includes(settings.store_name)) {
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
  await Promise.allSettled([
    catalogStore.fetchStoreSettings(),
    catalogStore.fetchCategories(),
  ])
})
</script>

<template>
  <v-app class="jarir-app">
    <template v-if="isAdminLayout">
      <router-view />
    </template>

    <template v-else>
      <MainHeader
        ref="headerRef"
        @toggle-mobile-nav="mobileNavOpen = !mobileNavOpen"
      />

      <MegaMenuNav />

      <MobileNavDrawer v-model="mobileNavOpen" />

      <v-main class="store-main">
        <router-view v-slot="{ Component }">
          <transition name="page-fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </v-main>

      <SiteFooter />

      <MobileBottomNav
        @open-categories="mobileNavOpen = true"
        @focus-search="handleFocusSearch"
      />
    </template>
  </v-app>
</template>

<style>
.jarir-app {
  background-color: #FFFFFF !important;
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
