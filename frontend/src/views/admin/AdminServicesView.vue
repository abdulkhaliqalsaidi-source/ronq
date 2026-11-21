<template>
  <div>
    <div class="mb-5">
      <h1 class="text-h5 font-weight-black text-navy mb-1">الخدمات المتخصصة (B2B، الاستبدال، الصيانة)</h1>
      <p class="text-body-2 text-grey-darken-1 mb-0">
        إدارة طلبات تسعير الشركات، تقييمات استبدال الأجهزة، وتذاكر مركز الصيانة والضمان
      </p>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="b2bQuotes">عروض أسعار الشركات (B2B)</v-tab>
        <v-tab value="tradeInQuotes">طلبات الاستبدال (Trade-In)</v-tab>
        <v-tab value="repairTickets">تذاكر الصيانة (Care)</v-tab>
      </v-tabs>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <!-- B2B Quotes -->
      <v-table v-if="activeTab === 'b2bQuotes'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">رقم الطلب</th>
            <th class="text-right">الشركة</th>
            <th class="text-right">المشروع</th>
            <th class="text-right">العرض المالي</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراء</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && b2bQuotes.length === 0">
            <td colspan="6" class="text-center text-grey py-8">لا توجد طلبات تسعير شركات</td>
          </tr>
          <tr v-for="q in b2bQuotes" :key="q.id">
            <td class="font-weight-black text-navy">{{ q.rfq_number }}</td>
            <td>{{ q.company_name }}</td>
            <td class="text-caption">{{ q.project_title || '—' }}</td>
            <td class="font-weight-bold">{{ q.total_quoted_amount || 'غير مسعر' }}</td>
            <td><v-chip size="x-small" color="primary" variant="tonal">{{ q.status }}</v-chip></td>
            <td><v-btn size="x-small" variant="tonal" color="#0096C7" @click="openEdit(q)">تحديث</v-btn></td>
          </tr>
        </tbody>
      </v-table>

      <!-- Trade-In Quotes -->
      <v-table v-else-if="activeTab === 'tradeInQuotes'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">الجوال</th>
            <th class="text-right">الجهاز</th>
            <th class="text-right">القيمة المقدرة</th>
            <th class="text-right">كود القسيمة</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراء</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && tradeInQuotes.length === 0">
            <td colspan="6" class="text-center text-grey py-8">لا توجد طلبات استبدال</td>
          </tr>
          <tr v-for="t in tradeInQuotes" :key="t.id">
            <td class="font-weight-bold">{{ t.customer_phone }}</td>
            <td>{{ t.device_name }}</td>
            <td class="font-weight-bold text-navy">{{ t.estimated_voucher_value }} ر.س</td>
            <td class="text-caption">{{ t.voucher_code || '—' }}</td>
            <td><v-chip size="x-small" color="primary" variant="tonal">{{ t.status }}</v-chip></td>
            <td><v-btn size="x-small" variant="tonal" color="#0096C7" @click="openEdit(t)">تحديث</v-btn></td>
          </tr>
        </tbody>
      </v-table>

      <!-- Repair Tickets -->
      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th class="text-right">رقم التذكرة</th>
            <th class="text-right">العميل</th>
            <th class="text-right">الجهاز</th>
            <th class="text-right">التكلفة</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراء</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && repairTickets.length === 0">
            <td colspan="6" class="text-center text-grey py-8">لا توجد تذاكر صيانة</td>
          </tr>
          <tr v-for="r in repairTickets" :key="r.id">
            <td class="font-weight-black text-navy">{{ r.ticket_number }}</td>
            <td>{{ r.customer_name }}</td>
            <td>{{ r.device_name }}</td>
            <td class="font-weight-bold">{{ r.repair_cost }} ر.س</td>
            <td><v-chip size="x-small" color="primary" variant="tonal">{{ r.status }}</v-chip></td>
            <td><v-btn size="x-small" variant="tonal" color="#0096C7" @click="openEdit(r)">تحديث</v-btn></td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Edit Modal -->
    <v-dialog v-model="editDialog" max-width="520">
      <v-card rounded="lg" class="pa-5">
        <h2 class="text-h6 font-weight-black text-navy mb-4">تحديث الحالة والبيانات</h2>
        <v-form @submit.prevent="saveEdit">
          <template v-if="activeTab === 'b2bQuotes'">
            <v-select
              v-model="editForm.status"
              :items="['pending', 'quote_sent', 'accepted', 'po_issued', 'rejected']"
              label="الحالة"
              variant="outlined"
              density="comfortable"
              class="mb-3"
            />
            <v-text-field v-model="editForm.total_quoted_amount" type="number" step="0.01" label="إجمالي العرض المالي" variant="outlined" density="comfortable" class="mb-3" />
            <v-textarea v-model="editForm.admin_notes" label="ملاحظات المبيعات" rows="3" variant="outlined" density="comfortable" />
          </template>
          <template v-else-if="activeTab === 'tradeInQuotes'">
            <v-select
              v-model="editForm.status"
              :items="['estimated', 'handed_over', 'voucher_issued']"
              label="الحالة"
              variant="outlined"
              density="comfortable"
              class="mb-3"
            />
            <v-text-field v-model="editForm.estimated_voucher_value" type="number" step="0.01" label="قيمة القسيمة" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model="editForm.voucher_code" label="كود القسيمة" variant="outlined" density="comfortable" />
          </template>
          <template v-else>
            <v-select
              v-model="editForm.status"
              :items="['received', 'in_diagnosis', 'waiting_parts', 'repaired', 'ready_for_pickup', 'delivered']"
              label="حالة الصيانة"
              variant="outlined"
              density="comfortable"
              class="mb-3"
            />
            <v-text-field v-model="editForm.repair_cost" type="number" step="0.01" label="تكلفة الصيانة" variant="outlined" density="comfortable" class="mb-3" />
            <v-textarea v-model="editForm.technician_notes" label="تقرير الفني" rows="3" variant="outlined" density="comfortable" />
          </template>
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
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useAdminOperationsStore } from '@/stores/adminOperations'

const route = useRoute()
const router = useRouter()
const opsStore = useAdminOperationsStore()
const {
  loading,
  saving,
  error: errorMessage,
  b2bQuotes,
  tradeInQuotes,
  repairTickets,
} = storeToRefs(opsStore)

const validTabs = ['b2bQuotes', 'tradeInQuotes', 'repairTickets']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'b2bQuotes')

const editDialog = ref(false)
const editForm = ref({})

function loadTab() {
  return opsStore.fetchServices(activeTab.value)
}

function openEdit(item) {
  editForm.value = { ...item }
  editDialog.value = true
}

async function saveEdit() {
  await opsStore.updateService(activeTab.value, editForm.value.id, editForm.value)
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

