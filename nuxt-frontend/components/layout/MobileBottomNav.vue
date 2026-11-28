<script setup lang="ts">
import { computed } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { useWishlistStore } from '~/stores/wishlist'
import { useCompareStore } from '~/stores/compare'

const emit = defineEmits<{
  (e: 'open-categories'): void
  (e: 'focus-search'): void
}>()

const route = useRoute()
const { isArabic } = useAppLocale()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()

const wishlistCount = computed(() => wishlistStore.count)
const compareCount = computed(() => compareStore.count)
const currentPath = computed(() => route.path)
</script>

<template>
  <nav class="mobile-bottom-nav d-lg-none" :aria-label="isArabic ? 'التنقل السريع' : 'Quick Navigation'">
    <NuxtLink to="/" class="bottom-item" :class="{ active: currentPath === '/' }">
      <v-icon size="22">mdi-home-outline</v-icon>
      <span>{{ $t('nav.home') }}</span>
    </NuxtLink>

    <button type="button" class="bottom-item" :class="{ active: currentPath.startsWith('/category') }" @click="emit('open-categories')">
      <v-icon size="22">mdi-view-grid-outline</v-icon>
      <span>{{ isArabic ? 'الأقسام' : 'Categories' }}</span>
    </button>

    <button type="button" class="bottom-item" @click="emit('focus-search')">
      <v-icon size="22">mdi-magnify</v-icon>
      <span>{{ $t('search.submit') }}</span>
    </button>

    <NuxtLink to="/compare" class="bottom-item" :class="{ active: currentPath === '/compare' }">
      <div class="icon-wrap">
        <v-icon size="22">mdi-scale-balance</v-icon>
        <span v-if="compareCount > 0" class="item-badge">{{ compareCount }}</span>
      </div>
      <span>{{ $t('nav.compare') }}</span>
    </NuxtLink>

    <NuxtLink to="/wishlist" class="bottom-item" :class="{ active: currentPath === '/wishlist' }">
      <div class="icon-wrap">
        <v-icon size="22">mdi-heart-outline</v-icon>
        <span v-if="wishlistCount > 0" class="item-badge">{{ wishlistCount }}</span>
      </div>
      <span>{{ isArabic ? 'المفضلة' : 'Wishlist' }}</span>
    </NuxtLink>
  </nav>
</template>

<style scoped>
.mobile-bottom-nav {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 95;
  height: 62px;
  padding-bottom: env(safe-area-inset-bottom, 0px);
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(10px);
  border-top: 1px solid var(--jarir-border);
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  box-shadow: 0 -4px 16px rgba(24, 24, 24, 0.05);
}

.bottom-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  color: var(--midad-text-secondary);
  text-decoration: none;
  background: transparent;
  border: none;
  cursor: pointer;
  font-size: 0.68rem;
  font-weight: 700;
  padding: 4px 2px;
  transition: color 0.15s ease;
}

.bottom-item.active,
.bottom-item:hover {
  color: var(--midad-primary);
}

.icon-wrap {
  position: relative;
  display: inline-flex;
}

.item-badge {
  position: absolute;
  top: -5px;
  inset-inline-end: -8px;
  min-width: 16px;
  height: 16px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--midad-primary);
  color: #fff;
  font-size: 0.65rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
