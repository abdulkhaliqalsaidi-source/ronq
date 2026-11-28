<script setup lang="ts">
import { computed } from 'vue'
import type { Brand, Category } from '~/types/catalog'

const props = withDefaults(defineProps<{
  categories?: Category[]
  currentCategory?: string
  brands?: Array<Brand & { count?: number }>
  selectedBrand?: string
  minRating?: number | null
}>(), {
  categories: () => [],
  currentCategory: '',
  brands: () => [],
  selectedBrand: '',
  minRating: null,
})

const emit = defineEmits<{
  (e: 'update:selectedBrand', val: string): void
  (e: 'update:minRating', val: number | null): void
  (e: 'select-category', slug: string): void
  (e: 'reset'): void
}>()

const hasActiveFilters = computed(() => Boolean(props.selectedBrand || props.minRating !== null))

function onBrandToggle(slug: string, event: Event) {
  const checked = (event.target as HTMLInputElement).checked
  emit('update:selectedBrand', checked ? slug : '')
}

function resetAll() {
  emit('update:selectedBrand', '')
  emit('update:minRating', null)
  emit('reset')
}
</script>

<template>
  <aside class="facet-sidebar jarir-card bg-white pa-4">
    <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
      <div class="d-flex align-center ga-2">
        <v-icon size="18" color="#9E1F63">mdi-tune-variant</v-icon>
        <h2 class="text-subtitle-2 font-weight-black text-navy mb-0">تصفية النتائج</h2>
      </div>
      <button
        v-if="hasActiveFilters"
        type="button"
        class="text-caption text-jarir-red font-weight-bold reset-btn"
        @click="resetAll"
      >
        إعادة ضبط
      </button>
    </div>

    <div v-if="categories.length > 0" class="filter-group mb-5">
      <div class="group-title text-caption font-weight-black text-navy mb-2">الأقسام</div>
      <div class="categories-list">
        <div
          v-for="cat in categories"
          :key="cat.slug"
          class="cat-item d-flex justify-space-between align-center py-1 cursor-pointer"
          :class="{ active: currentCategory === cat.slug }"
          @click="$emit('select-category', cat.slug)"
        >
          <span class="text-caption text-grey-darken-3">{{ cat.name }}</span>
          <span v-if="cat.count !== undefined" class="text-caption text-grey">({{ cat.count }})</span>
        </div>
      </div>
    </div>

    <div v-if="brands.length > 0" class="filter-group mb-5">
      <div class="group-title text-caption font-weight-black text-navy mb-2">العلامة التجارية</div>
      <div class="brands-list max-h-48 overflow-y-auto">
        <div
          v-for="b in brands"
          :key="b.slug"
          class="brand-item d-flex align-center justify-space-between py-1 cursor-pointer"
        >
          <label class="custom-checkbox d-flex align-center ga-2 cursor-pointer w-100">
            <input
              type="checkbox"
              :checked="selectedBrand === b.slug"
              @change="onBrandToggle(b.slug, $event)"
            />
            <span class="checkmark" />
            <span class="text-caption text-grey-darken-3">{{ b.name }}</span>
          </label>
          <span v-if="b.count !== undefined" class="text-caption text-grey">({{ b.count }})</span>
        </div>
      </div>
    </div>

    <div class="filter-group mb-4">
      <div class="group-title text-caption font-weight-black text-navy mb-2">تقييم العملاء</div>
      <div class="ratings-list">
        <div
          v-for="rate in [4, 3]"
          :key="rate"
          class="rating-option d-flex align-center ga-2 py-1 cursor-pointer"
          :class="{ active: minRating === rate }"
          @click="$emit('update:minRating', minRating === rate ? null : rate)"
        >
          <input
            type="radio"
            :checked="minRating === rate"
            :aria-label="`${rate} نجوم فأكثر`"
            name="rating_filter"
            class="rating-radio"
          />
          <div class="d-flex align-center ga-1">
            <v-icon
              v-for="star in 5"
              :key="star"
              size="14"
              :color="star <= rate ? '#D4AF37' : '#d1d5db'"
            >
              mdi-star
            </v-icon>
          </div>
          <span class="text-caption text-grey-darken-2">فأكثر</span>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
.text-jarir-red { color: var(--midad-primary); }
.facet-sidebar { border: 1px solid var(--jarir-border); }
.reset-btn { background: none; border: none; cursor: pointer; padding: 0; }
.reset-btn:hover { text-decoration: underline; }
.cat-item:hover, .cat-item.active { color: var(--midad-primary); font-weight: 700; }
.custom-checkbox { user-select: none; }
.custom-checkbox input { accent-color: var(--midad-primary); cursor: pointer; width: 15px; height: 15px; }
.rating-radio { accent-color: var(--midad-primary); cursor: pointer; }
.cursor-pointer { cursor: pointer; }
</style>
