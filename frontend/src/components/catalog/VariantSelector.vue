<template>
  <div v-if="hasVariants" class="variant-selector-wrap my-4">
    <!-- Color Swatches (if color options exist) -->
    <div v-if="colorOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">اللون:</span>
        <span class="text-caption font-weight-black text-jarir-red">{{ selectedColor }}</span>
      </div>
      <div class="d-flex flex-wrap gap-2">
        <button
          v-for="color in colorOptions"
          :key="color"
          type="button"
          class="color-chip d-flex align-center gap-2"
          :class="{ active: selectedColor === color }"
          @click="selectColor(color)"
        >
          <span
            class="color-dot"
            :style="{ backgroundColor: getColorHex(color) }"
          ></span>
          <span class="text-caption font-weight-medium">{{ color }}</span>
        </button>
      </div>
    </div>

    <!-- Storage / Size Options (if storage options exist) -->
    <div v-if="storageOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">السعة / الحجم:</span>
        <span class="text-caption font-weight-black text-navy">{{ selectedStorage }}</span>
      </div>
      <div class="d-flex flex-wrap gap-2">
        <button
          v-for="storage in storageOptions"
          :key="storage"
          type="button"
          class="storage-pill text-caption font-weight-bold"
          :class="{ active: selectedStorage === storage }"
          @click="selectStorage(storage)"
        >
          {{ storage }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  variants: { type: Array, default: () => [] },
  modelValue: { type: Object, default: null },
})

const emit = defineEmits(['update:modelValue'])

const selectedColor = ref('')
const selectedStorage = ref('')

const hasVariants = computed(() => Array.isArray(props.variants) && props.variants.length > 0)

const colorOptions = computed(() => {
  const set = new Set()
  props.variants.forEach((v) => {
    const col = v.attributes?.color || v.attributes?.اللون
    if (col) set.add(col)
  })
  return Array.from(set)
})

const storageOptions = computed(() => {
  const set = new Set()
  props.variants.forEach((v) => {
    const st = v.attributes?.storage || v.attributes?.السعة || v.attributes?.الحجم
    if (st) set.add(st)
  })
  return Array.from(set)
})

function getColorHex(name) {
  const map = {
    'أسود': '#1f2937',
    'أسود فلكي': '#111827',
    'أبيض': '#f9fafb',
    'فضي': '#e5e7eb',
    'رمادي': '#9ca3af',
    'تيتانيوم طبيعي': '#8d867c',
    'تيتانيوم صحراوي': '#c8b69b',
    'تيتانيوم أزرق': '#2a3b5c',
    'أزرق': '#2563eb',
    'ذهبي': '#f59e0b',
    'أخضر': '#10b981',
    'وردي': '#ec4899',
  }
  return map[name] || '#6b7280'
}

function findMatchingVariant(color, storage) {
  return props.variants.find((v) => {
    const vColor = v.attributes?.color || v.attributes?.اللون
    const vStorage = v.attributes?.storage || v.attributes?.السعة || v.attributes?.الحجم
    const matchCol = !color || vColor === color
    const matchSt = !storage || vStorage === storage
    return matchCol && matchSt
  }) || props.variants[0]
}

function selectColor(color) {
  selectedColor.value = color
  const matched = findMatchingVariant(color, selectedStorage.value)
  emit('update:modelValue', matched)
}

function selectStorage(storage) {
  selectedStorage.value = storage
  const matched = findMatchingVariant(selectedColor.value, storage)
  emit('update:modelValue', matched)
}

watch(() => props.variants, (newVars) => {
  if (newVars && newVars.length > 0) {
    const first = newVars[0]
    selectedColor.value = first.attributes?.color || first.attributes?.اللون || ''
    selectedStorage.value = first.attributes?.storage || first.attributes?.السعة || first.attributes?.الحجم || ''
    emit('update:modelValue', first)
  }
}, { immediate: true })
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.color-chip {
  background: #ffffff;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  padding: 5px 12px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.color-chip:hover {
  border-color: #1A2330;
}

.color-chip.active {
  border-color: #D4070E;
  background: #fff5f5;
}

.color-dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  border: 1px solid rgba(0, 0, 0, 0.15);
  display: inline-block;
}

.storage-pill {
  background: #ffffff;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  padding: 6px 14px;
  color: #374151;
  cursor: pointer;
  transition: all 0.15s ease;
}

.storage-pill:hover {
  border-color: #1A2330;
}

.storage-pill.active {
  border-color: #D4070E;
  background: #D4070E;
  color: #ffffff;
}
</style>
