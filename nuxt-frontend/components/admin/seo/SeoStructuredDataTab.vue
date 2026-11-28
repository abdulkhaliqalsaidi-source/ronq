<script setup>
import { ref, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const mode = shallowRef('path')
const routePath = shallowRef('/')
const rawJsonLd = shallowRef('')
const validating = shallowRef(false)
const errorMessage = shallowRef('')
const report = ref(null)

async function runValidation() {
  validating.value = true
  errorMessage.value = ''
  report.value = null
  try {
    const payload = mode.value === 'path' ? { path: routePath.value.trim() } : { json_ld: rawJsonLd.value.trim() }
    const { data } = await seoAdminApi.structuredData.validate(payload)
    report.value = data
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر التحقق من البيانات المنظمة.'
  } finally {
    validating.value = false
  }
}
</script>

<template>
  <div>
    <v-card rounded="lg" elevation="0" class="pa-5 border mb-5">
      <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-4">
        <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">مدقق البيانات المنظمة (Schema.org & JSON-LD Validator)</h2>
        <v-btn-toggle v-model="mode" mandatory density="compact" color="#4A1942" variant="outlined">
          <v-btn value="path" size="small">فحص صفحة من الموقع</v-btn>
          <v-btn value="json" size="small">لصق كود JSON-LD</v-btn>
        </v-btn-toggle>
      </div>

      <v-text-field
        v-if="mode === 'path'"
        v-model="routePath"
        label="مسار الصفحة (مثال: / أو /product/la-roche-posay-vit-c-serum-30ml أو /category/skincare)"
        variant="outlined"
        density="comfortable"
        dir="ltr"
        class="mb-3"
      />
      <v-textarea
        v-else
        v-model="rawJsonLd"
        label="كود JSON-LD للتحقق"
        rows="6"
        variant="outlined"
        dir="ltr"
        class="mb-3"
      />

      <v-btn color="#4A1942" class="text-white font-weight-bold" prepend-icon="mdi-check-decagram-outline" :loading="validating" @click="runValidation">
        تحقق من صحة Schema
      </v-btn>
    </v-card>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card v-if="report" rounded="lg" elevation="0" class="pa-5 border">
      <div class="d-flex flex-wrap align-center ga-3 mb-3">
        <v-chip :color="report.valid ? 'success' : 'error'" variant="flat" class="font-weight-bold">
          {{ report.valid ? 'البيانات المنظمة صالحة' : 'توجد أخطاء في Schema' }}
        </v-chip>
        <span class="text-caption text-grey">الأنواع المكتشفة: {{ (report.types || []).join(', ') || 'لا يوجد' }}</span>
      </div>

      <v-alert v-if="report.errors?.length" type="error" variant="tonal" class="mb-3">
        <div v-for="(err, idx) in report.errors" :key="idx">• {{ err }}</div>
      </v-alert>
      <v-alert v-if="report.warnings?.length" type="warning" variant="tonal" class="mb-3">
        <div v-for="(w, idx) in report.warnings" :key="idx">• {{ w }}</div>
      </v-alert>
      <pre v-if="report.blocks || report.results" class="pa-3 rounded border bg-grey-lighten-5 text-caption" dir="ltr" style="white-space: pre-wrap;">{{ JSON.stringify(report.blocks || report.results, null, 2) }}</pre>
    </v-card>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
