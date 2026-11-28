<template>
  <div v-if="code" class="coupon-code d-flex flex-wrap align-center ga-2 mt-3">
    <span class="text-caption">{{ description || $t('affiliate.coupon') }}</span>
    <code dir="ltr" class="coupon-value">{{ code }}</code>
    <v-btn size="small" variant="text" color="primary" prepend-icon="mdi-content-copy" @click="copyCode">
      {{ copied ? $t('affiliate.copied') : $t('affiliate.copyCode') }}
    </v-btn>
    <span v-if="copyError" class="text-caption text-error" role="status">{{ copyError }}</span>
  </div>
</template>

<script setup>
import { shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'

const props = defineProps({ code: { type: String, default: '' }, description: { type: String, default: '' } })
const { t } = useI18n()
const copied = shallowRef(false)
const copyError = shallowRef('')

async function copyCode() {
  copyError.value = ''
  try {
    await navigator.clipboard.writeText(props.code)
    copied.value = true
    window.setTimeout(() => { copied.value = false }, 1800)
  } catch {
    copyError.value = t('affiliate.copyFailed')
  }
}
</script>

<style scoped>
.coupon-value { background: #f1f5f9; border: 1px dashed #94a3b8; border-radius: 6px; padding: .3rem .55rem; font-weight: 700; }
</style>
