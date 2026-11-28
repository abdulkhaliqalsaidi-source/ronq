<template>
  <div>
    <div class="mb-5">
      <h1 class="text-h5 font-weight-black text-navy mb-1">الإشعارات وسجل الإرسال</h1>
      <p class="text-body-2 text-grey-darken-1 mb-0">
        تعديل قوالب رسائل البريد والواتساب وSMS ومتابعة سجل الإرسال الفعلي
      </p>
    </div>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="templates">قوالب الإشعارات</v-tab>
        <v-tab value="logs">سجل الإرسال</v-tab>
      </v-tabs>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <v-table v-if="activeTab === 'templates'" density="comfortable">
        <thead>
          <tr>
            <th class="text-start">الرمز</th>
            <th class="text-start">الاسم</th>
            <th class="text-start">القناة</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">تعديل</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && templates.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد قوالب مسجلة</td>
          </tr>
          <tr v-for="t in templates" :key="t.id">
            <td class="text-caption font-weight-bold">{{ t.code }}</td>
            <td class="font-weight-bold text-navy">{{ t.name }}</td>
            <td><v-chip size="x-small" variant="tonal">{{ t.channel }}</v-chip></td>
            <td>
              <v-chip size="x-small" :color="t.is_active ? 'success' : 'grey'" variant="tonal">
                {{ t.is_active ? 'مفعل' : 'معطل' }}
              </v-chip>
            </td>
            <td>
              <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openEdit(t)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المستلم</th>
            <th class="text-start">القناة</th>
            <th class="text-start">الموضوع</th>
            <th class="text-start">الحالة</th>
            <th class="text-start">التوقيت</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && logs.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد سجلات إرسال</td>
          </tr>
          <tr v-for="l in logs" :key="l.id">
            <td class="font-weight-bold">{{ l.recipient }}</td>
            <td>{{ l.channel }}</td>
            <td class="text-caption">{{ l.subject || '—' }}</td>
            <td>
              <v-chip size="x-small" :color="l.status === 'sent' ? 'success' : l.status === 'failed' ? 'error' : 'warning'" variant="tonal">
                {{ l.status }}
              </v-chip>
            </td>
            <td class="text-caption text-grey">{{ formatDate(l.created_at) }}</td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <v-dialog v-model="editDialog" max-width="580">
      <v-card rounded="lg" class="pa-5">
        <h2 class="text-h6 font-weight-black text-navy mb-4">تعديل قالب الإشعار</h2>
        <v-form @submit.prevent="saveTemplate">
          <v-text-field v-model="editForm.name" label="اسم القالب" variant="outlined" density="comfortable" required class="mb-3" />
          <v-text-field v-model="editForm.subject_template" label="قالب الموضوع" variant="outlined" density="comfortable" class="mb-3" />
          <v-textarea v-model="editForm.body_template" label="نص القالب" rows="4" variant="outlined" density="comfortable" required class="mb-2" />
          <v-switch v-model="editForm.is_active" label="مفعل" color="#0096C7" hide-details />
          <div class="d-flex justify-end ga-2 mt-4">
            <v-btn variant="text" @click="editDialog = false">إلغاء</v-btn>
            <v-btn type="submit" color="#0D2240" class="text-white font-weight-bold" :loading="saving">حفظ</v-btn>
          </div>
        </v-form>
      </v-card>
    </v-dialog>
  </div>
</template>

<script setup>
definePageMeta({ layout: 'admin', middleware: 'admin-auth', adminTitle: 'الإشعارات وسجل الإرسال' })
useSeoMeta({ title: 'الإشعارات والقوالب — رَوْنَق', robots: 'noindex, nofollow' })
import { onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminOperationsStore } from '~/stores/adminOperations'

const route = useRoute()
const router = useRouter()
const opsStore = useAdminOperationsStore()
const { loading, saving, templates, notificationLogs: logs } = storeToRefs(opsStore)

const validTabs = ['templates', 'logs']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'templates')

const editDialog = ref(false)
const editForm = ref({})

function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString('ar-SA') : '—'
}

function loadTab() {
  return opsStore.fetchNotifications(activeTab.value)
}

function openEdit(t) {
  editForm.value = { ...t }
  editDialog.value = true
}

async function saveTemplate() {
  await opsStore.updateTemplate(editForm.value.id, editForm.value)
  editDialog.value = false
}

watch(activeTab, (tab) => {
  router.replace({ query: { ...route.query, tab } })
  loadTab()
})
onMounted(loadTab)
</script>

<style scoped>
.text-navy {
  color: #0D2240;
}
</style>

