<script setup lang="ts">
import { ref } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import type { Product } from '~/types/catalog'
import ProductCard from '~/components/ProductCard.vue'
import FlashCountdownBadge from '~/components/home/FlashCountdownBadge.vue'

withDefaults(defineProps<{
  title: string
  products?: Product[]
  viewAllUrl?: string | Record<string, unknown> | null
  showCountdown?: boolean
}>(), {
  products: () => [],
  viewAllUrl: null,
  showCountdown: false,
})

const { isArabic } = useAppLocale()
const trackRef = ref<HTMLElement | null>(null)

function scroll(direction: 'next' | 'prev') {
  if (!trackRef.value) return
  const step = 320
  const delta = isArabic.value
    ? (direction === 'next' ? -step : step)
    : (direction === 'next' ? step : -step)
  trackRef.value.scrollBy({ left: delta, behavior: 'smooth' })
}
</script>

<template>
  <section class="product-carousel-section my-7">
    <div class="section-header">
      <div class="d-flex flex-wrap align-center ga-3">
        <h2 class="section-title">{{ title }}</h2>
        <FlashCountdownBadge v-if="showCountdown" />
      </div>

      <div class="d-flex align-center ga-2">
        <NuxtLink v-if="viewAllUrl" :to="viewAllUrl" class="view-all-link">
          <span>{{ $t('home.viewAll') }}</span>
          <v-icon size="15">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        </NuxtLink>

        <button
          type="button"
          class="carousel-arrow d-none d-sm-flex"
          :aria-label="isArabic ? 'السابق' : 'Previous'"
          @click="scroll('prev')"
        >
          <v-icon size="18">{{ isArabic ? 'mdi-chevron-right' : 'mdi-chevron-left' }}</v-icon>
        </button>
        <button
          type="button"
          class="carousel-arrow d-none d-sm-flex"
          :aria-label="isArabic ? 'التالي' : 'Next'"
          @click="scroll('next')"
        >
          <v-icon size="18">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        </button>
      </div>
    </div>

    <div ref="trackRef" class="carousel-track">
      <div v-for="product in products" :key="product.id" class="carousel-item">
        <ProductCard :product="product" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.section-title {
  font-size: 1.25rem;
  font-weight: 900;
  color: var(--midad-obsidian);
  margin: 0;
  position: relative;
  padding-inline-start: 12px;
}

.section-title::before {
  content: '';
  position: absolute;
  inset-inline-start: 0;
  top: 4px;
  bottom: 4px;
  width: 4px;
  border-radius: 4px;
  background: var(--midad-primary);
}

.view-all-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--midad-primary);
  font-size: 0.82rem;
  font-weight: 800;
  text-decoration: none;
  padding: 5px 12px;
  border-radius: 999px;
  background: var(--midad-primary-light);
  transition: background 0.15s ease, color 0.15s ease;
}

.view-all-link:hover {
  background: var(--midad-primary);
  color: #ffffff;
}

.carousel-arrow {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid var(--jarir-border);
  background: #ffffff;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--midad-obsidian);
  transition: all 0.15s ease;
}

.carousel-arrow:hover {
  background: var(--midad-obsidian);
  color: #ffffff;
  border-color: var(--midad-obsidian);
}

.carousel-track {
  display: flex;
  gap: 14px;
  overflow-x: auto;
  scroll-behavior: smooth;
  scroll-snap-type: x proximity;
  padding-bottom: 6px;
  scrollbar-width: none;
}

.carousel-track::-webkit-scrollbar {
  display: none;
}

.carousel-item {
  flex: 0 0 232px;
  scroll-snap-align: start;
}

@media (max-width: 640px) {
  .section-title { font-size: 1.05rem; }
  .carousel-item { flex: 0 0 172px; }
}
</style>
