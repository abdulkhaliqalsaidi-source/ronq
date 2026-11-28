<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = withDefaults(defineProps<{
  value?: boolean | null
}>(), {
  value: null,
})

const { t } = useI18n()
const label = computed(() =>
  props.value === true
    ? t('affiliate.inStock')
    : props.value === false
      ? t('affiliate.outOfStock')
      : t('affiliate.availabilityUnknown')
)
const stateClass = computed(() =>
  props.value === true ? 'is-available' : props.value === false ? 'is-unavailable' : 'is-unknown'
)
const icon = computed(() =>
  props.value === true
    ? 'mdi-check-circle-outline'
    : props.value === false
      ? 'mdi-close-circle-outline'
      : 'mdi-help-circle-outline'
)
</script>

<template>
  <span class="availability" :class="stateClass" role="status">
    <v-icon size="15" class="me-1">{{ icon }}</v-icon>{{ label }}
  </span>
</template>

<style scoped>
.availability { display: inline-flex; align-items: center; font-size: .8rem; }
.is-available { color: #047857; }
.is-unavailable { color: #b91c1c; }
.is-unknown { color: #64748b; }
</style>
