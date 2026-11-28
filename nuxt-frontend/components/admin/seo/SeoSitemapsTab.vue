<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const loading = shallowRef(false)
const errorMessage = shallowRef('')
const statusData = ref(null)

async function loadSitemaps() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.sitemaps.status()
    statusData.value = data
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل حالة Sitemap و Robots.txt.'
  } finally {
    loading.value = false
  }
}

onMounted(loadSitemaps)
</script>

<template>
  <div>
    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>
    <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" class="mb-4" />

    <v-row v-if="statusData">
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">خريطة الموقع الديناميكية (Sitemap XML)</h2>
            <v-chip :color="statusData.sitemap_ok ? 'success' : 'error'" size="small" variant="tonal">
              {{ statusData.sitemap_ok ? 'سليم ونشط' : 'يحتاج مراجعة' }}
            </v-chip>
          </div>
          <p class="text-caption text-grey-darken-1 mb-3">
            الرابط: <a :href="statusData.sitemap_index_url" target="_blank" rel="noopener" dir="ltr">{{ statusData.sitemap_index_url }}</a>
            · الإجمالي: <strong>{{ statusData.total_urls }}</strong> رابطاً قابلاً للفهرسة
          </p>
          <v-table density="compact">
            <thead>
              <tr><th class="text-start">القسم</th><th class="text-start">الروابط المضمنة</th><th class="text-start">ملف XML</th></tr>
            </thead>
            <tbody>
              <tr v-for="(cnt, sec) in statusData.sections" :key="sec">
                <td class="font-weight-bold">{{ sec }}</td>
                <td class="tabular-nums">{{ cnt }}</td>
                <td dir="ltr" class="text-caption">/sitemaps/{{ sec }}.xml</td>
              </tr>
            </tbody>
          </v-table>
        </v-card>
      </v-col>

      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">ملف Robots.txt</h2>
            <v-chip :color="statusData.robots_ok ? 'success' : 'error'" size="small" variant="tonal">
              {{ statusData.robots_ok ? 'يسمح بالفهرسة' : 'تحذير: يحجب صفحات مهمة' }}
            </v-chip>
          </div>
          <p class="text-caption text-grey-darken-1 mb-3">
            لتعديل قواعد Robots.txt أو إيقاف/تفعيل الأقسام في Sitemap انتقل إلى تبويب إعدادات SEO.
          </p>
          <pre class="pa-3 rounded border bg-grey-lighten-5 text-caption" dir="ltr" style="white-space: pre-wrap;">{{ statusData.robots_txt }}</pre>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
