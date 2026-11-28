<script setup lang="ts">
import { computed, shallowRef, watch } from 'vue'
import type { ProductVariant } from '~/types/catalog'

const props = withDefaults(defineProps<{
  variants?: ProductVariant[]
  modelValue?: ProductVariant | null
}>(), {
  variants: () => [],
  modelValue: null,
})

const emit = defineEmits<{
  (e: 'update:modelValue', value: ProductVariant | null): void
}>()

const selectedColor = shallowRef('')
const selectedStorage = shallowRef('')

const hasVariants = computed(() => Array.isArray(props.variants) && props.variants.length > 0)

function pickColor(v: ProductVariant): string {
  const attrs = v.attributes || {}
  return attrs.color || attrs['اللون'] || attrs.shade || attrs['درجة اللون'] || ''
}

function pickStorage(v: ProductVariant): string {
  const attrs = v.attributes || {}
  return attrs.volume || attrs.size || attrs.storage || attrs['الحجم'] || attrs['المقاس'] || attrs['السعة'] || ''
}

const colorOptions = computed(() => {
  const set = new Set<string>()
  props.variants.forEach((v) => {
    const col = pickColor(v)
    if (col) set.add(col)
  })
  return Array.from(set)
})

const storageOptions = computed(() => {
  const set = new Set<string>()
  props.variants.forEach((v) => {
    const st = pickStorage(v)
    if (st) set.add(st)
  })
  return Array.from(set)
})

function getColorHex(name: string): string {
  const map: Record<string, string> = {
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

function findMatchingVariant(color: string, storage: string): ProductVariant | null {
  return (
    props.variants.find((v) => {
      const matchCol = !color || pickColor(v) === color
      const matchSt = !storage || pickStorage(v) === storage
      return matchCol && matchSt
    }) ||
    props.variants[0] ||
    null
  )
}

function selectColor(color: string) {
  selectedColor.value = color
  emit('update:modelValue', findMatchingVariant(color, selectedStorage.value))
}

function selectStorage(storage: string) {
  selectedStorage.value = storage
  emit('update:modelValue', findMatchingVariant(selectedColor.value, storage))
}

watch(
  () => props.variants,
  (newVars) => {
    if (newVars && newVars.length > 0) {
      const first = newVars[0]
      selectedColor.value = pickColor(first)
      selectedStorage.value = pickStorage(first)
      emit('update:modelValue', first)
    }
  },
  { immediate: true }
)
</script>

<template>
  <div v-if="hasVariants" class="variant-selector-wrap my-4">
    <div v-if="colorOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">اللون / الدرجة:</span>
        <span class="text-caption font-weight-black text-jarir-red">{{ selectedColor }}</span>
      </div>
      <div class="d-flex flex-wrap ga-2">
        <button
          v-for="color in colorOptions"
          :key="color"
          type="button"
          class="color-chip d-flex align-center ga-2"
          :class="{ active: selectedColor === color }"
          @click="selectColor(color)"
        >
          <span class="color-dot" :style="{ backgroundColor: getColorHex(color) }" />
          <span class="text-caption font-weight-medium">{{ color }}</span>
        </button>
      </div>
    </div>

    <div v-if="storageOptions.length > 0" class="variant-group mb-4">
      <div class="d-flex justify-space-between align-center mb-2">
        <span class="text-caption font-weight-bold text-navy">الحجم / التركيز:</span>
        <span class="text-caption font-weight-black text-navy">{{ selectedStorage }}</span>
      </div>
      <div class="d-flex flex-wrap ga-2">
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

<style scoped>
.text-navy { color: var(--midad-text); }
.text-jarir-red { color: var(--midad-primary); }
.color-chip { background: #ffffff; border: 1px solid var(--jarir-border); border-radius: 6px; padding: 5px 12px; cursor: pointer; transition: all 0.15s ease; }
.color-chip:hover { border-color: var(--midad-primary); }
.color-chip.active { border-color: var(--midad-primary); background: var(--midad-primary-light); }
.color-dot { width: 14px; height: 14px; border-radius: 50%; border: 1px solid rgba(0, 0, 0, 0.15); display: inline-block; }
.storage-pill { background: #ffffff; border: 1px solid var(--jarir-border); border-radius: 6px; padding: 6px 14px; color: var(--midad-text); cursor: pointer; transition: all 0.15s ease; }
.storage-pill:hover { border-color: var(--midad-primary); }
.storage-pill.active { border-color: var(--midad-primary); background: var(--midad-primary); color: #ffffff; }
</style>
