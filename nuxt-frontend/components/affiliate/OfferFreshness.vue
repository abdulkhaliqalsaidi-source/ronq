<script setup lang="ts">
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'

const props = withDefaults(defineProps<{
  syncedAt?: string
  isStale?: boolean
}>(), {
  syncedAt: '',
  isStale: false,
})

const { locale, t } = useI18n()
const label = computed(() => {
  if (props.isStale) return t('affiliate.priceMayBeOutdated')
  if (!props.syncedAt) return t('affiliate.updateUnknown')
  const parsed = new Date(props.syncedAt)
  if (Number.isNaN(parsed.getTime())) return t('affiliate.updateUnknown')
  const date = new Intl.DateTimeFormat(locale.value || 'ar', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(parsed)
  return t('affiliate.lastUpdated', { date })
})
</script>

<template>
  <span class="freshness text-caption" :class="isStale ? 'text-warning' : 'text-grey-darken-1'">
    <v-icon size="14" class="me-1">{{ isStale ? 'mdi-clock-alert-outline' : 'mdi-clock-check-outline' }}</v-icon>
    {{ label }}
  </span>
</template>

<style scoped>
.freshness { display: inline-flex; align-items: center; }
</style>
