<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const { formatDateTime } = useSeoAdmin()

const loading = shallowRef(false)
const measuring = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')
const cwvData = ref(null)

const measureUrl = shallowRef('https://rawnaq.sa/')
const measurePageType = shallowRef('home')
const measureStrategy = shallowRef('mobile')

async function loadCwv() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.cwv.summary()
    cwvData.value = data
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل قياسات Core Web Vitals.'
  } finally {
    loading.value = false
  }
}

async function runMeasurement() {
  if (!measureUrl.value.trim()) return
  measuring.value = true
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    await seoAdminApi.cwv.measure({
      url: measureUrl.value.trim(),
      page_type: measurePageType.value,
      strategy: measureStrategy.value,
    })
    noticeMessage.value = 'تم جلب قياسات PageSpeed Insights وتسجيلها بنجاح.'
    await loadCwv()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر قياس الأداء عبر PageSpeed Insights.'
  } finally {
    measuring.value = false
  }
}

function vitalColor(status) {
  return { good: 'success', needs_improvement: 'warning', poor: 'error' }[status] || 'grey'
}

onMounted(loadCwv)
</script>

<template>
  <div>
    <v-alert type="info" variant="tonal" density="compact" class="mb-4">
      أهداف Google المعتمدة: <strong>LCP ≤ 2.5 ثانية</strong> · <strong>INP ≤ 200 ms</strong> · <strong>CLS ≤ 0.1</strong>.
      يتم الفصل التام بين بيانات المختبر (Lighthouse Lab Data) وبيانات المستخدمين الفعلية (Chrome UX Report Field Data).
    </v-alert>

    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <!-- Measure Form -->
    <v-card rounded="lg" elevation="0" class="pa-4 border mb-5">
      <div class="d-flex flex-wrap align-center ga-3">
        <v-text-field v-model="measureUrl" label="الرابط العام المراد قياسه" density="compact" variant="outlined" hide-details class="flex-grow-1" dir="ltr" />
        <v-select
          v-model="measurePageType"
          :items="[{ title: 'الرئيسية', value: 'home' }, { title: 'منتج', value: 'product' }, { title: 'تصنيف', value: 'category' }, { title: 'مقال', value: 'article' }]"
          label="النوع"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 150px;"
        />
        <v-select
          v-model="measureStrategy"
          :items="[{ title: 'الجوال (Mobile)', value: 'mobile' }, { title: 'سطح المكتب (Desktop)', value: 'desktop' }]"
          label="المنصة"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 180px;"
        />
        <v-btn color="#4A1942" class="text-white font-weight-bold" :disabled="!cwvData?.psi_enabled" :loading="measuring" @click="runMeasurement">
          قياس عبر PageSpeed Insights
        </v-btn>
      </div>
      <div v-if="cwvData && !cwvData.psi_enabled" class="text-caption text-warning mt-2">
        قياس PageSpeed Insights غير مفعّل حالياً؛ فعّله من تبويب إعدادات SEO لبدء سحب القياسات الحقيقية.
      </div>
    </v-card>

    <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" class="mb-4" />

    <v-row v-if="cwvData">
      <!-- Lab Data Card -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">بيانات المختبر (Lighthouse Lab Data)</h2>
            <v-chip size="x-small" color="#4A1942" variant="tonal">Lab Data</v-chip>
          </div>
          <div v-if="!cwvData.has_lab_data" class="text-center text-caption text-grey py-6">
            لا تتوفر قياسات Lab Data بعد.
          </div>
          <v-table v-else density="compact">
            <thead><tr><th>الرابط</th><th>المنصة</th><th>Score</th><th>LCP</th><th>INP</th><th>CLS</th><th>الحالة</th></tr></thead>
            <tbody>
              <tr v-for="rec in cwvData.lab_records" :key="rec.id">
                <td class="text-caption" dir="ltr">{{ rec.url }}</td>
                <td class="text-caption">{{ rec.strategy }}</td>
                <td class="font-weight-bold">{{ rec.performance_score ?? '—' }}</td>
                <td class="text-caption tabular-nums">{{ rec.lcp_ms ? `${(rec.lcp_ms / 1000).toFixed(2)}s` : '—' }}</td>
                <td class="text-caption tabular-nums">{{ rec.inp_ms ? `${Math.round(rec.inp_ms)}ms` : '—' }}</td>
                <td class="text-caption tabular-nums">{{ rec.cls ?? '—' }}</td>
                <td><v-chip size="x-small" :color="vitalColor(rec.status)" variant="tonal">{{ rec.status }}</v-chip></td>
              </tr>
            </tbody>
          </v-table>
        </v-card>
      </v-col>

      <!-- Field Data Card -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">بيانات المستخدمين الفعلية (CrUX Field Data)</h2>
            <v-chip size="x-small" color="#0E8A47" variant="tonal">Field Data</v-chip>
          </div>
          <div v-if="!cwvData.has_field_data" class="text-center text-caption text-grey py-6">
            لا تتوفر بيانات CrUX Field Data بعد (يتطلب توفر زيارات كافية في Chrome UX Report).
          </div>
          <v-table v-else density="compact">
            <thead><tr><th>الرابط</th><th>المنصة</th><th>LCP</th><th>INP</th><th>CLS</th><th>الحالة</th><th>التاريخ</th></tr></thead>
            <tbody>
              <tr v-for="rec in cwvData.field_records" :key="rec.id">
                <td class="text-caption" dir="ltr">{{ rec.url }}</td>
                <td class="text-caption">{{ rec.strategy }}</td>
                <td class="text-caption tabular-nums">{{ rec.lcp_ms ? `${(rec.lcp_ms / 1000).toFixed(2)}s` : '—' }}</td>
                <td class="text-caption tabular-nums">{{ rec.inp_ms ? `${Math.round(rec.inp_ms)}ms` : '—' }}</td>
                <td class="text-caption tabular-nums">{{ rec.cls ?? '—' }}</td>
                <td><v-chip size="x-small" :color="vitalColor(rec.status)" variant="tonal">{{ rec.status }}</v-chip></td>
                <td class="text-caption">{{ formatDateTime(rec.measured_at) }}</td>
              </tr>
            </tbody>
          </v-table>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
