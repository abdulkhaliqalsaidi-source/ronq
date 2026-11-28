<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const emit = defineEmits(['open-settings'])
const { formatDateTime } = useSeoAdmin()

const loading = shallowRef(false)
const syncing = shallowRef(false)
const inspecting = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const gscData = ref(null)
const inspectUrlInput = shallowRef('')
const inspectResult = ref(null)

async function loadGsc() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.searchConsole.analytics({ days: 28 })
    gscData.value = data
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل بيانات Search Console.'
  } finally {
    loading.value = false
  }
}

async function syncNow() {
  syncing.value = true
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.searchConsole.sync(28)
    noticeMessage.value = `تمت مزامنة Search Console (${data.page_rows_imported} صف صفحة، ${data.query_rows_imported} صف كلمة مفتاحية).`
    await loadGsc()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'فشلت مزامنة Search Console.'
  } finally {
    syncing.value = false
  }
}

async function inspectUrl() {
  if (!inspectUrlInput.value.trim()) return
  inspecting.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.searchConsole.inspectUrl(inspectUrlInput.value.trim())
    inspectResult.value = data
    await loadGsc()
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر فحص الرابط عبر URL Inspection API.'
  } finally {
    inspecting.value = false
  }
}

onMounted(loadGsc)
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>
    <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" class="mb-4" />

    <template v-if="gscData">
      <!-- Connection Status Card -->
      <v-card rounded="lg" elevation="0" class="pa-4 border mb-5">
        <div class="d-flex flex-wrap justify-space-between align-center ga-3">
          <div>
            <div class="d-flex align-center ga-2 mb-1">
              <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">Google Search Console</h2>
              <v-chip size="x-small" :color="gscData.connection?.configured ? 'success' : 'warning'" variant="tonal">
                {{ gscData.connection?.configured ? 'مرتبط ومهيأ' : 'يتطلب إعداداً وتفويضاً يدوياً' }}
              </v-chip>
            </div>
            <p class="text-caption text-grey-darken-1 mb-0">
              آخر تحديث للبيانات: <strong>{{ formatDateTime(gscData.connection?.last_synced_at) }}</strong>
              <span v-if="gscData.connection?.site_url"> · الخاصية: <span dir="ltr">{{ gscData.connection.site_url }}</span></span>
            </p>
          </div>
          <div class="d-flex flex-wrap ga-2">
            <v-btn variant="outlined" color="#4A1942" @click="emit('open-settings')">إعدادات الربط</v-btn>
            <v-btn color="#4A1942" class="text-white font-weight-bold" :disabled="!gscData.connection?.configured" :loading="syncing" @click="syncNow">
              مزامنة البيانات الآن
            </v-btn>
          </div>
        </div>
        <v-alert v-if="gscData.connection?.requires_manual_configuration" type="info" variant="tonal" density="compact" class="mt-3">
          لا يتم اختلاق بيانات Search Console. لإظهار النقرات والظهور والترتيب والكلمات المفتاحية، أضف بيانات اعتماد Google Service Account أو OAuth2 وفعّل الربط في تبويب إعدادات SEO.
        </v-alert>
        <v-alert v-if="gscData.connection?.last_error" type="warning" variant="tonal" density="compact" class="mt-2">
          {{ gscData.connection.last_error }}
        </v-alert>
      </v-card>

      <!-- Summary KPIs -->
      <v-row class="mb-5">
        <v-col cols="6" sm="3">
          <v-card rounded="lg" elevation="0" class="pa-4 border">
            <div class="text-caption text-grey">إجمالي النقرات</div>
            <div class="text-h5 font-weight-black text-navy tabular-nums">{{ gscData.summary?.total_clicks ?? 0 }}</div>
          </v-card>
        </v-col>
        <v-col cols="6" sm="3">
          <v-card rounded="lg" elevation="0" class="pa-4 border">
            <div class="text-caption text-grey">إجمالي الظهور</div>
            <div class="text-h5 font-weight-black text-navy tabular-nums">{{ gscData.summary?.total_impressions ?? 0 }}</div>
          </v-card>
        </v-col>
        <v-col cols="6" sm="3">
          <v-card rounded="lg" elevation="0" class="pa-4 border">
            <div class="text-caption text-grey">متوسط CTR</div>
            <div class="text-h5 font-weight-black text-navy tabular-nums">{{ gscData.summary?.avg_ctr_pct ?? 0 }}%</div>
          </v-card>
        </v-col>
        <v-col cols="6" sm="3">
          <v-card rounded="lg" elevation="0" class="pa-4 border">
            <div class="text-caption text-grey">متوسط الترتيب</div>
            <div class="text-h5 font-weight-black text-navy tabular-nums">{{ gscData.summary?.avg_position ?? 0 }}</div>
          </v-card>
        </v-col>
      </v-row>

      <!-- URL Inspection API Box -->
      <v-card rounded="lg" elevation="0" class="pa-4 border mb-5">
        <h3 class="text-subtitle-2 font-weight-black text-navy mb-2">فحص الفهرسة الرسمي من Google (URL Inspection API — منفصل عن الزحف الداخلي)</h3>
        <div class="d-flex flex-wrap ga-2 mb-3">
          <v-text-field v-model="inspectUrlInput" placeholder="https://rawnaq.sa/product/..." density="compact" variant="outlined" hide-details class="flex-grow-1" dir="ltr" />
          <v-btn color="#4A1942" class="text-white" :disabled="!gscData.connection?.configured" :loading="inspecting" @click="inspectUrl">فحص عبر Google API</v-btn>
        </div>
        <div v-if="inspectResult" class="pa-3 rounded border bg-grey-lighten-5 text-caption">
          <strong>الحكم:</strong> {{ inspectResult.verdict }} · <strong>التغطية:</strong> {{ inspectResult.coverage_state }} ·
          <strong>الفهرسة:</strong> {{ inspectResult.indexing_state }} · <strong>Google Canonical:</strong> <span dir="ltr">{{ inspectResult.google_canonical }}</span>
        </div>
      </v-card>

      <!-- Queries & Pages Breakdown -->
      <v-row v-if="gscData.has_data">
        <v-col cols="12" md="6">
          <v-card rounded="lg" elevation="0" class="border h-100">
            <div class="pa-3 border-b font-weight-bold text-navy">أبرز الكلمات المفتاحية</div>
            <v-table density="compact">
              <thead><tr><th>الكلمة</th><th>نقرات</th><th>ظهور</th><th>CTR</th><th>الترتيب</th></tr></thead>
              <tbody>
                <tr v-for="q in gscData.top_queries" :key="q.query">
                  <td class="text-caption font-weight-bold">{{ q.query }}</td>
                  <td class="text-caption tabular-nums">{{ q.clicks }}</td>
                  <td class="text-caption tabular-nums">{{ q.impressions }}</td>
                  <td class="text-caption tabular-nums">{{ q.ctr_pct }}%</td>
                  <td class="text-caption tabular-nums">{{ q.avg_pos }}</td>
                </tr>
              </tbody>
            </v-table>
          </v-card>
        </v-col>
        <v-col cols="12" md="6">
          <v-card rounded="lg" elevation="0" class="border h-100">
            <div class="pa-3 border-b font-weight-bold text-navy">صفحات بظهور مرتفع وCTR منخفض / صفحات متراجعة</div>
            <v-table density="compact">
              <thead><tr><th>الصفحة</th><th>نقرات</th><th>ظهور</th><th>CTR</th></tr></thead>
              <tbody>
                <tr v-for="p in gscData.high_impressions_low_ctr_pages" :key="p.page_url">
                  <td class="text-caption" dir="ltr">{{ p.page_url }}</td>
                  <td class="text-caption tabular-nums">{{ p.clicks }}</td>
                  <td class="text-caption tabular-nums">{{ p.impressions }}</td>
                  <td class="text-caption text-warning font-weight-bold">{{ p.ctr_pct }}%</td>
                </tr>
                <tr v-if="!gscData.high_impressions_low_ctr_pages?.length">
                  <td colspan="4" class="text-center text-caption text-grey py-4">لا توجد صفحات مرصودة ضمن هذا الشرط.</td>
                </tr>
              </tbody>
            </v-table>
          </v-card>
        </v-col>
      </v-row>
    </template>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
