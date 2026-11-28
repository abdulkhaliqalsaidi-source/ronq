<script setup>
defineProps({
  search: { type: String, default: '' },
  minPrice: { type: [String, Number], default: '' },
  maxPrice: { type: [String, Number], default: '' },
  inStock: { type: Boolean, default: false },
  ordering: { type: String, default: '-created_at' },
})

defineEmits(['update:search', 'update:minPrice', 'update:maxPrice', 'update:inStock', 'update:ordering'])

const sortOptions = [
  { title: 'ترتيب رَوْنَق', value: '-created_at' },
  { title: 'السعر: الأقل أولاً', value: 'price' },
  { title: 'السعر: الأعلى أولاً', value: '-price' },
  { title: 'الاسم', value: 'name' },
]
</script>

<template>
  <section class="catalog-filters" aria-label="تصفية المنتجات">
    <v-text-field
      :model-value="search"
      placeholder="ابحث في منتجات رَوْنَق"
      prepend-inner-icon="mdi-magnify"
      variant="outlined"
      density="compact"
      clearable
      hide-details
      aria-label="ابحث في المنتجات"
      @update:model-value="$emit('update:search', $event || '')"
    />
    <v-text-field
      :model-value="minPrice"
      type="number"
      min="0"
      placeholder="من السعر"
      variant="outlined"
      density="compact"
      hide-details
      aria-label="أقل سعر"
      @update:model-value="$emit('update:minPrice', $event || '')"
    />
    <v-text-field
      :model-value="maxPrice"
      type="number"
      min="0"
      placeholder="إلى السعر"
      variant="outlined"
      density="compact"
      hide-details
      aria-label="أعلى سعر"
      @update:model-value="$emit('update:maxPrice', $event || '')"
    />
    <v-select
      :model-value="ordering"
      :items="sortOptions"
      variant="outlined"
      density="compact"
      hide-details
      label="الترتيب"
      @update:model-value="$emit('update:ordering', $event)"
    />
    <v-checkbox
      :model-value="inStock"
      label="متوفر فقط"
      color="primary"
      density="compact"
      hide-details
      @update:model-value="$emit('update:inStock', $event)"
    />
  </section>
</template>

<style scoped>
.catalog-filters { display: grid; grid-template-columns: minmax(220px, 2fr) repeat(2, minmax(110px, .8fr)) minmax(150px, 1fr) auto; align-items: center; gap: 10px; margin: 18px 0; }
@media (max-width: 900px) { .catalog-filters { grid-template-columns: repeat(2, minmax(0, 1fr)); } .catalog-filters > :first-child { grid-column: 1 / -1; } }
@media (max-width: 520px) { .catalog-filters { gap: 7px; } }
</style>
