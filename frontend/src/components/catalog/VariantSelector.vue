<template>
  <div v-if="hasVariants" class="variant-selector-wrap my-4">
    <!-- Color / Shade Swatches -->
    <div v-if="colorOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">اللون / الدرجة:</span>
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

    <!-- Volume / Size / Concentration Options -->
    <div v-if="storageOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">الحجم / التركيز:</span>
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
import { computed, shallowRef, watch } from 'vue'

const props = defineProps({
  variants: { type: Array, default: () => [] },
  modelValue: { type: Object, default: null },
})

const emit = defineEmits(['update:modelValue'])

const selectedColor = shallowRef('')
const selectedStorage = shallowRef('')

const hasVariants = computed(() => Array.isArray(props.variants) && props.variants.length > 0)

const colorOptions = computed(() => {
  const set = new Set()
  props.variants.forEach((v) => {
    const col = v.attributes?.color || v.attributes?.اللون || v.attributes?.shade || v.attributes?.['درجة اللون']
    if (col) set.add(col)
  })
  return Array.from(set)
})

const storageOptions = computed(() => {
  const set = new Set()
  props.variants.forEach((v) => {
    const st = v.attributes?.volume || v.attributes?.size || v.attributes?.storage || v.attributes?.الحجم || v.attributes?.المقاس || v.attributes?.السعة
    if (st) set.add(st)
  })
  return Array.from(set)
})

function getColorHex(name) {
  const map = {
    'أسود': '#1f2937',
    'أبيض': '#f9fafb',
    'كريم': '#f5f0e6',
    'كاميل': '#c19a6b',
    'خمري': '#6b1d3a',
    'برقوقي': '#4A1942',
    'وردي': '#e89eb8',
    'نيود': '#d9b5a0',
    'أحمر ياقوتي': '#9b1b30',
    'ذهبي': '#C9A96E',
    'فضي': '#d1d5db',
    'رمادي': '#9ca3af',
    'أخضر': '#2e7d32',
  }
  return map[name] || '#8B4A6B'
}

function findMatchingVariant(color, storage) {
  return props.variants.find((v) => {
    const vColor = v.attributes?.color || v.attributes?.اللون || v.attributes?.shade || v.attributes?.['درجة اللون']
    const vStorage = v.attributes?.volume || v.attributes?.size || v.attributes?.storage || v.attributes?.الحجم || v.attributes?.المقاس || v.attributes?.السعة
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
    selectedColor.value = first.attributes?.color || first.attributes?.اللون || first.attributes?.shade || first.attributes?.['درجة اللون'] || ''
    selectedStorage.value = first.attributes?.volume || first.attributes?.size || first.attributes?.storage || first.attributes?.الحجم || first.attributes?.المقاس || first.attributes?.السعة || ''
    emit('update:modelValue', first)
  }
}, { immediate: true })
</script>

<style scoped>
.text-navy {
  color: var(--midad-text);
}
.text-jarir-red {
  color: var(--midad-primary);
}

.color-chip {
  background: #ffffff;
  border: 1px solid var(--jarir-border);
  border-radius: 6px;
  padding: 5px 12px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.color-chip:hover {
  border-color: var(--midad-primary);
}

.color-chip.active {
  border-color: var(--midad-primary);
  background: var(--midad-primary-light);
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
  border: 1px solid var(--jarir-border);
  border-radius: 6px;
  padding: 6px 14px;
  color: var(--midad-text);
  cursor: pointer;
  transition: all 0.15s ease;
}

.storage-pill:hover {
  border-color: var(--midad-primary);
}

.storage-pill.active {
  border-color: var(--midad-primary);
  background: var(--midad-primary);
  color: #ffffff;
}
</style>
