<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const emit = defineEmits(['updated'])
const { severityColor, severityLabel, statusLabel, formatDateTime } = useSeoAdmin()

const loading = shallowRef(false)
const verifyingId = shallowRef(null)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const alerts = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)
const severityFilter = shallowRef('')
const statusFilter = shallowRef('')
const pageTypeFilter = shallowRef('')
const searchQuery = shallowRef('')

const detailDialog = ref(false)
const activeAlert = ref(null)

async function loadAlerts() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.alerts.list({
      page: page.value,
      severity: severityFilter.value || undefined,
      status: statusFilter.value || undefined,
      page_type: pageTypeFilter.value || undefined,
      search: searchQuery.value || undefined,
    })
    alerts.value = data.results ?? data ?? []
    totalCount.value = data.count ?? alerts.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل التنبيهات.'
  } finally {
    loading.value = false
  }
}

async function changeStatus(alert, status) {
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.alerts.updateStatus(alert.id, { status })
    Object.assign(alert, data)
    noticeMessage.value = `تم تحديث حالة التنبيه إلى "${statusLabel(status)}".`
    emit('updated')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحديث حالة التنبيه.'
  }
}

async function verifyAndResolve(alert) {
  verifyingId.value = alert.id
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.alerts.verifyResolve(alert.id)
    Object.assign(alert, data.alert)
    noticeMessage.value = data.resolved
      ? `تم التحقق عبر إعادة الفحص (#${data.scan_run.id}): اختفت المشكلة وتم إغلاق التنبيه.`
      : `أُعيد فحص ${alert.affected_url} (#${data.scan_run.id}) ولا تزال المشكلة قائمة، لذا بقي التنبيه مفتوحاً.`
    emit('updated')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'فشل التحقق من حل التنبيه.'
  } finally {
    verifyingId.value = null
  }
}

function openDetails(alert) {
  activeAlert.value = alert
  detailDialog.value = true
}

watch([page, severityFilter, statusFilter, pageTypeFilter], loadAlerts)
onMounted(loadAlerts)
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="info" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="searchQuery"
          placeholder="بحث في التنبيهات أو الروابط..."
          prepend-inner-icon="mdi-magnify"
          density="compact"
          variant="outlined"
          hide-details
          style="min-width: 220px; max-width: 280px;"
          @keyup.enter="page = 1; loadAlerts()"
        />
        <v-select
          v-model="severityFilter"
          :items="[{ title: 'كل المستويات', value: '' }, { title: 'حرج (Critical)', value: 'critical' }, { title: 'عالي (High)', value: 'high' }, { title: 'متوسط (Medium)', value: 'medium' }, { title: 'منخفض (Low)', value: 'low' }]"
          label="الخطورة"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 170px;"
        />
        <v-select
          v-model="statusFilter"
          :items="[
            { title: 'كل الحالات', value: '' },
            { title: 'جديد', value: 'new' },
            { title: 'قيد المعالجة', value: 'in_progress' },
            { title: 'يحتاج مراجعة يدوية', value: 'needs_manual_review' },
            { title: 'تم الحل', value: 'resolved' },
            { title: 'متجاهل', value: 'ignored' },
          ]"
          label="الحالة"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 185px;"
        />
        <v-select
          v-model="pageTypeFilter"
          :items="[{ title: 'كل الصفحات', value: '' }, { title: 'الرئيسية', value: 'home' }, { title: 'منتج', value: 'product' }, { title: 'تصنيف', value: 'category' }, { title: 'مقال', value: 'article' }]"
          label="نوع الصفحة"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 150px;"
        />
        <v-btn variant="tonal" color="#4A1942" size="small" @click="page = 1; loadAlerts()">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">الخطورة</th>
            <th class="text-start">المشكلة والرابط</th>
            <th class="text-start">النوع</th>
            <th class="text-start">تاريخ الاكتشاف</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !alerts.length">
            <td colspan="6" class="text-center text-grey py-8">لا توجد تنبيهات مطابقة للتصفية الحالية.</td>
          </tr>
          <tr v-for="alert in alerts" :key="alert.id">
            <td>
              <v-chip size="x-small" :color="severityColor(alert.severity)" variant="flat" class="font-weight-bold">
                {{ severityLabel(alert.severity) }}
              </v-chip>
            </td>
            <td>
              <div class="font-weight-bold text-navy text-body-2">{{ alert.title }}</div>
              <div class="text-caption text-grey-darken-1" dir="ltr">{{ alert.affected_url }}</div>
            </td>
            <td class="text-caption">{{ alert.issue_type }}</td>
            <td class="text-caption text-grey">{{ formatDateTime(alert.detected_at) }}</td>
            <td>
              <v-chip size="x-small" :color="alert.status === 'resolved' ? 'success' : alert.status === 'ignored' ? 'grey' : 'warning'" variant="tonal">
                {{ statusLabel(alert.status) }}
              </v-chip>
            </td>
            <td class="text-no-wrap">
              <v-btn size="x-small" variant="text" color="#4A1942" @click="openDetails(alert)">التفاصيل</v-btn>
              <v-btn
                v-if="alert.status !== 'resolved'"
                size="x-small"
                variant="tonal"
                color="success"
                :loading="verifyingId === alert.id"
                @click="verifyAndResolve(alert)"
              >
                إعادة الفحص والتحقق
              </v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <v-dialog v-model="detailDialog" max-width="720">
      <v-card v-if="activeAlert" rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <div class="d-flex align-center ga-2">
            <v-chip size="small" :color="severityColor(activeAlert.severity)" variant="flat">{{ severityLabel(activeAlert.severity) }}</v-chip>
            <h3 class="text-h6 font-weight-black text-navy mb-0">{{ activeAlert.title }}</h3>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="detailDialog = false" />
        </div>

        <div class="text-caption text-grey mb-3" dir="ltr">{{ activeAlert.affected_url }} · {{ formatDateTime(activeAlert.detected_at) }}</div>
        <v-divider class="mb-3" />

        <div class="mb-3"><strong>الوصف:</strong> {{ activeAlert.description }}</div>
        <div class="mb-3"><strong>السبب:</strong> {{ activeAlert.cause }}</div>
        <div class="mb-3"><strong>التأثير على SEO:</strong> {{ activeAlert.seo_impact }}</div>
        <div class="mb-3 pa-3 rounded-lg" style="background: #FDF0F8;">
          <strong>الحل المقترح:</strong> {{ activeAlert.suggested_fix }}
        </div>
        <div v-if="activeAlert.affected_components?.length" class="mb-3 text-caption">
          <strong>المكونات المتأثرة:</strong>
          <v-chip v-for="comp in activeAlert.affected_components" :key="comp" size="x-small" class="ms-1" variant="outlined">{{ comp }}</v-chip>
        </div>

        <v-divider class="my-3" />
        <div class="d-flex flex-wrap justify-space-between align-center ga-2">
          <div class="d-flex flex-wrap ga-2">
            <v-btn size="small" variant="outlined" @click="changeStatus(activeAlert, 'in_progress')">قيد المعالجة</v-btn>
            <v-btn size="small" variant="outlined" color="warning" @click="changeStatus(activeAlert, 'needs_manual_review')">مراجعة يدوية</v-btn>
            <v-btn size="small" variant="outlined" color="grey" @click="changeStatus(activeAlert, 'ignored')">تجاهل</v-btn>
          </div>
          <v-btn
            v-if="activeAlert.status !== 'resolved'"
            color="success"
            class="text-white font-weight-bold"
            :loading="verifyingId === activeAlert.id"
            @click="verifyAndResolve(activeAlert)"
          >
            إعادة الفحص والتحقق من الحل
          </v-btn>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
