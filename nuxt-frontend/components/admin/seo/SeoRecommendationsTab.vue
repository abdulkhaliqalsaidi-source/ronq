<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const emit = defineEmits(['updated'])
const { severityColor, severityLabel, statusLabel } = useSeoAdmin()

const loading = shallowRef(false)
const generating = shallowRef(false)
const savingId = shallowRef(null)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const items = ref([])
const totalCount = shallowRef(0)
const page = shallowRef(1)
const statusFilter = shallowRef('pending')
const priorityFilter = shallowRef('')

const editDialog = ref(false)
const activeRec = ref(null)
const previewData = ref(null)
const editedProposedText = shallowRef('')

async function loadRecommendations() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.recommendations.list({
      page: page.value,
      status: statusFilter.value || undefined,
      priority: priorityFilter.value || undefined,
    })
    items.value = data.results ?? data ?? []
    totalCount.value = data.count ?? items.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل التوصيات.'
  } finally {
    loading.value = false
  }
}

async function generateNow() {
  generating.value = true
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.recommendations.generate()
    noticeMessage.value = `تم توليد ${data.created_count} توصية جديدة مبنية على بيانات الكتالوج والفحص الفعلية.`
    await loadRecommendations()
    emit('updated')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر توليد التوصيات.'
  } finally {
    generating.value = false
  }
}

async function openPreviewEdit(rec) {
  activeRec.value = rec
  previewData.value = null
  const currentChanges = rec.edited_changes && Object.keys(rec.edited_changes).length ? rec.edited_changes : rec.proposed_changes
  editedProposedText.value = currentChanges?.proposed || ''
  editDialog.value = true
  try {
    const { data } = await seoAdminApi.recommendations.preview(rec.id)
    previewData.value = data
  } catch {
    previewData.value = null
  }
}

async function applyRec(rec, withEdited = false) {
  savingId.value = rec.id
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    let editedChanges = null
    if (withEdited && rec.proposed_changes?.field) {
      editedChanges = { ...rec.proposed_changes, proposed: editedProposedText.value }
    }
    await seoAdminApi.recommendations.apply(rec.id, editedChanges)
    editDialog.value = false
    noticeMessage.value = 'تم اعتماد التوصية وحفظ التعديل في قاعدة البيانات.'
    await loadRecommendations()
    emit('updated')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تطبيق التوصية.'
  } finally {
    savingId.value = null
  }
}

async function rejectRec(rec) {
  savingId.value = rec.id
  errorMessage.value = ''
  try {
    await seoAdminApi.recommendations.reject(rec.id, 'رفض من لوحة التحكم')
    editDialog.value = false
    noticeMessage.value = 'تم رفض التوصية.'
    await loadRecommendations()
    emit('updated')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر رفض التوصية.'
  } finally {
    savingId.value = null
  }
}

watch([page, statusFilter, priorityFilter], loadRecommendations)
onMounted(loadRecommendations)
</script>

<template>
  <div>
    <v-alert type="info" variant="tonal" density="compact" class="mb-4">
      لا يقوم النظام بتعديل أي صفحة تلقائياً دون موافقة مدير الموقع. جميع الاقتراحات تستند إلى بيانات الكتالوج الفعلية دون اختلاق مواصفات أو تقييمات أو أسعار.
    </v-alert>

    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap justify-space-between align-center ga-3">
        <div class="d-flex flex-wrap ga-3">
          <v-select
            v-model="statusFilter"
            :items="[{ title: 'كل الحالات', value: '' }, { title: 'بانتظار الموافقة', value: 'pending' }, { title: 'تم التطبيق', value: 'applied' }, { title: 'مرفوض', value: 'rejected' }, { title: 'مراجعة بشرية', value: 'needs_review' }]"
            label="الحالة"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 170px;"
          />
          <v-select
            v-model="priorityFilter"
            :items="[{ title: 'كل الأولويات', value: '' }, { title: 'حرج', value: 'critical' }, { title: 'عالي', value: 'high' }, { title: 'متوسط', value: 'medium' }, { title: 'منخفض', value: 'low' }]"
            label="الأولوية"
            density="compact"
            variant="outlined"
            hide-details
            style="min-width: 150px;"
          />
        </div>
        <v-btn color="#4A1942" class="text-white font-weight-bold" prepend-icon="mdi-lightbulb-on-outline" :loading="generating" @click="generateNow">
          توليد التوصيات الذكية
        </v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <div v-if="!loading && !items.length" class="text-center text-grey py-10">
        لا توجد توصيات ضمن هذه التصفية. اضغط "توليد التوصيات الذكية" لتحليل الفجوات الحالية.
      </div>

      <v-list v-else lines="three" class="py-0">
        <template v-for="(rec, idx) in items" :key="rec.id">
          <v-list-item class="py-3">
            <template #prepend>
              <v-chip size="small" :color="severityColor(rec.priority)" variant="flat" class="me-3">
                {{ severityLabel(rec.priority) }}
              </v-chip>
            </template>

            <v-list-item-title class="font-weight-bold text-navy mb-1">
              {{ rec.problem_summary }}
              <v-chip size="x-small" variant="tonal" class="ms-2">{{ statusLabel(rec.status) }}</v-chip>
            </v-list-item-title>
            <v-list-item-subtitle class="text-body-2 text-grey-darken-2 mb-1">
              <strong>التوصية:</strong> {{ rec.recommendation_text }}
            </v-list-item-subtitle>
            <div class="text-caption text-grey">
              <span><strong>السبب:</strong> {{ rec.reason }}</span> ·
              <span><strong>الأثر المتوقع:</strong> {{ rec.expected_impact }}</span> ·
              <span dir="ltr">{{ rec.affected_url }}</span>
            </div>

            <template #append>
              <div class="d-flex flex-wrap ga-2">
                <v-btn size="small" variant="outlined" color="#4A1942" @click="openPreviewEdit(rec)">معاينة وتعديل</v-btn>
                <v-btn v-if="rec.status === 'pending'" size="small" color="success" variant="tonal" :loading="savingId === rec.id" @click="applyRec(rec, false)">تطبيق</v-btn>
                <v-btn v-if="rec.status === 'pending'" size="small" color="error" variant="text" :loading="savingId === rec.id" @click="rejectRec(rec)">رفض</v-btn>
              </div>
            </template>
          </v-list-item>
          <v-divider v-if="idx < items.length - 1" />
        </template>
      </v-list>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <v-dialog v-model="editDialog" max-width="680">
      <v-card v-if="activeRec" rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <h3 class="text-h6 font-weight-black text-navy mb-0">معاينة وتعديل التوصية قبل التطبيق</h3>
          <v-btn icon="mdi-close" variant="text" size="small" @click="editDialog = false" />
        </div>
        <p class="text-body-2 mb-2"><strong>المشكلة:</strong> {{ activeRec.problem_summary }}</p>
        <p class="text-caption text-grey-darken-1 mb-3"><strong>طريقة التطبيق:</strong> {{ activeRec.how_to_apply }}</p>

        <div v-if="activeRec.proposed_changes?.field && activeRec.proposed_changes?.proposed !== undefined" class="mb-4">
          <div class="text-caption text-grey mb-1">القيمة الحالية ({{ activeRec.proposed_changes.field }}): {{ activeRec.proposed_changes.current || 'فارغ' }}</div>
          <v-textarea v-model="editedProposedText" label="النص المقترح (يمكنك التعديل قبل التطبيق)" rows="3" variant="outlined" />
        </div>
        <div v-else class="pa-3 rounded border bg-grey-lighten-5 mb-4 text-caption">
          <pre style="white-space: pre-wrap;">{{ JSON.stringify(previewData?.changes || activeRec.proposed_changes, null, 2) }}</pre>
        </div>

        <div class="d-flex justify-end ga-2">
          <v-btn v-if="activeRec.status === 'pending'" color="error" variant="text" @click="rejectRec(activeRec)">رفض</v-btn>
          <v-btn v-if="activeRec.status === 'pending'" color="#4A1942" class="text-white font-weight-bold" :loading="savingId === activeRec.id" @click="applyRec(activeRec, true)">
            اعتماد وتطبيق التعديل
          </v-btn>
        </div>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
