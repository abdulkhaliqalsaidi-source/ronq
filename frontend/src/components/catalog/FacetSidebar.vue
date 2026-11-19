<template>
  <aside class="facet-sidebar jarir-card bg-white pa-4">
    <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
      <div class="d-flex align-center gap-2">
        <v-icon size="18" color="#1A2330">mdi-tune-variant</v-icon>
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

    <!-- Availability Toggle -->
    <div class="filter-group mb-5">
      <label class="custom-checkbox d-flex align-center gap-2 cursor-pointer">
        <input
          type="checkbox"
          :checked="inStock"
          @change="$emit('update:inStock', $event.target.checked)"
        />
        <span class="checkmark"></span>
        <span class="text-caption font-weight-bold text-navy">متوفر في المخزون فقط</span>
      </label>
    </div>

    <!-- Categories Filter (if categories available) -->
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

    <!-- Price Range Filter -->
    <div class="filter-group mb-5">
      <div class="group-title text-caption font-weight-black text-navy mb-2">نطاق السعر (ر.س)</div>
      <div class="d-flex align-center gap-2 mb-2">
        <input
          type="number"
          class="price-input"
          placeholder="من"
          :value="minPrice"
          @input="$emit('update:minPrice', $event.target.value)"
        />
        <span class="text-grey">—</span>
        <input
          type="number"
          class="price-input"
          placeholder="إلى"
          :value="maxPrice"
          @input="$emit('update:maxPrice', $event.target.value)"
        />
      </div>
      <!-- Quick price chips -->
      <div class="d-flex flex-wrap gap-1 mt-2">
        <button
          type="button"
          class="price-chip"
          @click="setPriceRange('', '100')"
        >
          أقل من 100
        </button>
        <button
          type="button"
          class="price-chip"
          @click="setPriceRange('100', '500')"
        >
          100 - 500
        </button>
        <button
          type="button"
          class="price-chip"
          @click="setPriceRange('500', '2000')"
        >
          500 - 2,000
        </button>
        <button
          type="button"
          class="price-chip"
          @click="setPriceRange('2000', '')"
        >
          أكثر من 2,000
        </button>
      </div>
    </div>

    <!-- Brands Filter (if brands available) -->
    <div v-if="brands.length > 0" class="filter-group mb-5">
      <div class="group-title text-caption font-weight-black text-navy mb-2">العلامة التجارية</div>
      <div class="brands-list max-h-48 overflow-y-auto">
        <div
          v-for="b in brands"
          :key="b.slug"
          class="brand-item d-flex align-center justify-space-between py-1 cursor-pointer"
        >
          <label class="custom-checkbox d-flex align-center gap-2 cursor-pointer w-100">
            <input
              type="checkbox"
              :checked="selectedBrand === b.slug"
              @change="$emit('update:selectedBrand', $event.target.checked ? b.slug : '')"
            />
            <span class="checkmark"></span>
            <span class="text-caption text-grey-darken-3">{{ b.name }}</span>
          </label>
          <span v-if="b.count !== undefined" class="text-caption text-grey">({{ b.count }})</span>
        </div>
      </div>
    </div>

    <!-- Customer Rating Filter -->
    <div class="filter-group mb-4">
      <div class="group-title text-caption font-weight-black text-navy mb-2">تقييم العملاء</div>
      <div class="ratings-list">
        <div
          v-for="rate in [4, 3]"
          :key="rate"
          class="rating-option d-flex align-center gap-2 py-1 cursor-pointer"
          :class="{ active: minRating === rate }"
          @click="$emit('update:minRating', minRating === rate ? null : rate)"
        >
          <input
            type="radio"
            :checked="minRating === rate"
            name="rating_filter"
            class="rating-radio"
          />
          <div class="d-flex align-center gap-1">
            <v-icon
              v-for="star in 5"
              :key="star"
              size="14"
              :color="star <= rate ? '#eab308' : '#d1d5db'"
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

<script setup>
import { computed } from 'vue'

const props = defineProps({
  categories: { type: Array, default: () => [] },
  currentCategory: { type: String, default: '' },
  brands: { type: Array, default: () => [] },
  selectedBrand: { type: String, default: '' },
  minPrice: { type: [String, Number], default: '' },
  maxPrice: { type: [String, Number], default: '' },
  inStock: { type: Boolean, default: false },
  minRating: { type: [Number, null], default: null },
})

const emit = defineEmits([
  'update:selectedBrand',
  'update:minPrice',
  'update:maxPrice',
  'update:inStock',
  'update:minRating',
  'select-category',
  'reset',
])

const hasActiveFilters = computed(() => {
  return (
    props.selectedBrand ||
    props.minPrice !== '' ||
    props.maxPrice !== '' ||
    props.inStock ||
    props.minRating !== null
  )
})

function setPriceRange(min, max) {
  emit('update:minPrice', min)
  emit('update:maxPrice', max)
}

function resetAll() {
  emit('update:selectedBrand', '')
  emit('update:minPrice', '')
  emit('update:maxPrice', '')
  emit('update:inStock', false)
  emit('update:minRating', null)
  emit('reset')
}
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.facet-sidebar {
  border: 1px solid #e5e7eb;
}

.reset-btn {
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
}

.reset-btn:hover {
  text-decoration: underline;
}

.cat-item:hover,
.cat-item.active {
  color: #D4070E;
  font-weight: 700;
}

.price-input {
  width: 100%;
  border: 1px solid #d1d5db;
  border-radius: 2px;
  padding: 6px 10px;
  font-size: 0.8rem;
  background: #f9fafb;
}

.price-input:focus {
  outline: none;
  border-color: #1A2330;
  background: #ffffff;
}

.price-chip {
  background: #f3f4f6;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 3px 8px;
  font-size: 0.72rem;
  color: #4b5563;
  cursor: pointer;
}

.price-chip:hover {
  background: #e5e7eb;
  color: #1A2330;
}

.custom-checkbox {
  user-select: none;
}

.custom-checkbox input {
  accent-color: #D4070E;
  cursor: pointer;
  width: 15px;
  height: 15px;
}

.rating-radio {
  accent-color: #D4070E;
  cursor: pointer;
}

.cursor-pointer {
  cursor: pointer;
}
</style>
