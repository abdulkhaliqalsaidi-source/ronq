<script setup lang="ts">
import { ref, shallowRef } from 'vue'
import MainHeader from '~/components/layout/MainHeader.vue'
import MegaMenuNav from '~/components/layout/MegaMenuNav.vue'
import MobileNavDrawer from '~/components/layout/MobileNavDrawer.vue'
import MobileBottomNav from '~/components/layout/MobileBottomNav.vue'
import SiteFooter from '~/components/layout/SiteFooter.vue'

const mobileNavOpen = shallowRef(false)
const headerRef = ref<{ focusSearchBar?: () => void } | null>(null)

function handleFocusSearch() {
  headerRef.value?.focusSearchBar?.()
}
</script>

<template>
  <div class="storefront-shell">
    <MainHeader
      ref="headerRef"
      @toggle-mobile-nav="mobileNavOpen = !mobileNavOpen"
    />

    <MegaMenuNav />

    <MobileNavDrawer v-model="mobileNavOpen" />

    <v-main class="store-main">
      <slot />
    </v-main>

    <SiteFooter />

    <MobileBottomNav
      @open-categories="mobileNavOpen = true"
      @focus-search="handleFocusSearch"
    />
  </div>
</template>
