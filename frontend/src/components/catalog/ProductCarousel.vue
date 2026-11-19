<template>
  <section class="product-carousel-section my-8">
    <div class="section-header d-flex align-center justify-space-between mb-4 pb-2 border-b">
      <div class="d-flex align-center gap-3">
        <h2 class="section-title text-h6 font-weight-black text-navy mb-0">{{ title }}</h2>
        <div v-if="countdown" class="countdown-badge d-flex align-center gap-1">
          <v-icon size="14" color="#D4070E">mdi-clock-outline</v-icon>
          <span class="font-weight-bold">{{ countdown }}</span>
        </div>
      </div>

      <div class="d-flex align-center gap-2">
        <router-link
          v-if="viewAllUrl"
          :to="viewAllUrl"
          class="view-all-link text-caption font-weight-bold text-jarir-red me-2"
        >
          عرض الكل
          <v-icon size="14">mdi-chevron-left</v-icon>
        </router-link>

        <!-- Scroll buttons -->
        <button
          class="carousel-arrow"
          @click="scroll('right')"
          aria-label="السابق"
        >
          <v-icon size="18">mdi-chevron-right</v-icon>
        </button>
        <button
          class="carousel-arrow"
          @click="scroll('left')"
          aria-label="التالي"
        >
          <v-icon size="18">mdi-chevron-left</v-icon>
        </button>
      </div>
    </div>

    <!-- Carousel Track -->
    <div ref="trackRef" class="carousel-track">
      <div
        v-for="product in products"
        :key="product.id"
        class="carousel-item"
      >
        <ProductCard :product="product" />
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref } from 'vue'
import ProductCard from '@/components/ProductCard.vue'

defineProps({
  title: {
    type: String,
    required: true,
  },
  products: {
    type: Array,
    default: () => [],
  },
  viewAllUrl: {
    type: [String, Object],
    default: null,
  },
  countdown: {
    type: String,
    default: '',
  },
})

const trackRef = ref(null)

function scroll(direction) {
  if (!trackRef.value) return
  const scrollAmount = direction === 'left' ? -300 : 300
  trackRef.value.scrollBy({ left: scrollAmount, behavior: 'smooth' })
}
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
  text-decoration: none;
}

.countdown-badge {
  background: #fef2f2;
  color: #D4070E;
  padding: 2px 10px;
  border-radius: 12px;
  border: 1px solid #fee2e2;
  font-size: 0.76rem;
}

.carousel-arrow {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid #d1d5db;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #1A2330;
  transition: all 0.15s ease;
}
.carousel-arrow:hover {
  background: #1A2330;
  color: #ffffff;
  border-color: #1A2330;
}

.carousel-track {
  display: flex;
  gap: 16px;
  overflow-x: auto;
  scroll-behavior: smooth;
  padding-bottom: 8px;
  scrollbar-width: thin;
}

.carousel-item {
  flex: 0 0 240px;
}
</style>
