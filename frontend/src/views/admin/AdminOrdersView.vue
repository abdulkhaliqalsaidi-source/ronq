<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">الطلبات والشحن والمدفوعات</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          متابعة الطلبات، تحديث حالات التوصيل، مراجعة إيصالات الدفع، وإدارة مناطق التوصيل
        </p>
      </div>

      <v-btn
        v-if="activeTab === 'zones' || activeTab === 'paymentMethods'"
        color="#0D2240"
        class="text-white font-weight-bold"
        prepend-icon="mdi-plus"
        @click="openSimpleCreate"
      >
        {{ activeTab === 'zones' ? 'إضافة منطقة توصيل' : 'إضافة طريقة دفع' }}
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <v-card rounded="lg" elevation="0" class="border">
      <v-tabs v-model="activeTab" color="#0096C7" class="border-b">
        <v-tab value="orders">الطلبات</v-tab>
        <v-tab value="proofs">إيصالات التحويل</v-tab>
        <v-tab value="paymentMethods">طرق الدفع</v-tab>
        <v-tab value="zones">مناطق التوصيل</v-tab>
      </v-tabs>

      <div v-if="activeTab === 'orders'" class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="filters.search"
          placeholder="ابحث برقم الطلب أو اسم العميل أو الهاتف..."
          prepend-inner-icon="mdi-magnify"
          variant="outlined"
          density="compact"
          hide-details
          style="min-width: 240px; max-width: 340px;"
          @keyup.enter="loadOrders"
        />
        <v-select
          v-model="filters.status"
          :items="orderStatusOptions"
          label="كل الحالات"
          variant="outlined"
          density="compact"
          hide-details
          clearable
          style="min-width: 180px; max-width: 220px;"
          @update:model-value="loadOrders"
        />
        <v-btn variant="tonal" color="#0D2240" size="small" @click="loadOrders">بحث</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#0096C7" />

      <!-- Orders Table -->
      <v-table v-if="activeTab === 'orders'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">رقم الطلب</th>
            <th class="text-right">العميل</th>
            <th class="text-right">الإجمالي</th>
            <th class="text-right">حالة الطلب</th>
            <th class="text-right">السداد</th>
            <th class="text-right">التاريخ</th>
            <th class="text-right">تفاصيل</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && orders.length === 0">
            <td colspan="7" class="text-center text-grey py-8">لا توجد طلبات مطابقة</td>
          </tr>
          <tr v-for="o in orders" :key="o.id">
            <td class="font-weight-black text-navy">{{ o.number }}</td>
            <td>
              <div class="font-weight-bold text-body-2">{{ o.customer_name }}</div>
              <div class="text-caption text-grey">{{ o.phone }}</div>
            </td>
            <td class="font-weight-bold">{{ o.total }} {{ o.currency_code }}</td>
            <td>
              <v-chip size="x-small" :color="statusColor(o.status)" variant="tonal">
                {{ statusLabel(o.status) }}
              </v-chip>
            </td>
            <td>
              <v-chip size="x-small" :color="o.payment_status === 'paid' ? 'success' : 'warning'" variant="tonal">
                {{ paymentStatusLabel(o.payment_status) }}
              </v-chip>
            </td>
            <td class="text-caption text-grey">{{ formatDate(o.created_at) }}</td>
            <td>
              <v-btn size="small" variant="tonal" color="#0096C7" @click="openOrderDetail(o)">
                إدارة
              </v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Payment Proofs Table -->
      <v-table v-else-if="activeTab === 'proofs'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">الطلب</th>
            <th class="text-right">طريقة الدفع</th>
            <th class="text-right">رقم العملية</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && proofs.length === 0">
            <td colspan="5" class="text-center text-grey py-8">لا توجد إيصالات مرفوعة</td>
          </tr>
          <tr v-for="pr in proofs" :key="pr.id">
            <td class="font-weight-bold text-navy">{{ pr.order_number }}</td>
            <td>{{ pr.method_name }}</td>
            <td class="text-caption">{{ pr.reference_number || '—' }}</td>
            <td>
              <v-chip
                size="x-small"
                :color="pr.status === 'confirmed' ? 'success' : pr.status === 'rejected' ? 'error' : 'warning'"
                variant="tonal"
              >
                {{ pr.status === 'confirmed' ? 'مؤكد' : pr.status === 'rejected' ? 'مرفوض' : 'بانتظار المراجعة' }}
              </v-chip>
            </td>
            <td>
              <div class="d-flex align-center ga-2">
                <v-btn
                  v-if="pr.receipt_image"
                  size="x-small"
                  variant="outlined"
                  :href="pr.receipt_image"
                  target="_blank"
                >
                  الإيصال
                </v-btn>
                <v-btn
                  v-if="pr.status === 'pending'"
                  size="x-small"
                  color="success"
                  @click="reviewProof(pr.id, 'confirmed')"
                >
                  اعتماد
                </v-btn>
                <v-btn
                  v-if="pr.status === 'pending'"
                  size="x-small"
                  color="error"
                  variant="tonal"
                  @click="reviewProof(pr.id, 'rejected')"
                >
                  رفض
                </v-btn>
              </div>
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Payment Methods Table -->
      <v-table v-else-if="activeTab === 'paymentMethods'" density="comfortable">
        <thead>
          <tr>
            <th class="text-right">الطريقة</th>
            <th class="text-right">النوع</th>
            <th class="text-right">رقم الحساب</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="pm in paymentMethods" :key="pm.id">
            <td class="font-weight-bold text-navy">{{ pm.name }}</td>
            <td class="text-caption">{{ pm.type }}</td>
            <td class="text-caption">{{ pm.account_number || '—' }}</td>
            <td>
              <v-chip size="x-small" :color="pm.is_active ? 'success' : 'grey'" variant="tonal">
                {{ pm.is_active ? 'مفعلة' : 'معطلة' }}
              </v-chip>
            </td>
            <td>
              <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openSimpleEdit(pm)" />
              <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteSimple('paymentMethods', pm.id)" />
            </td>
          </tr>
        </tbody>
      </v-table>

      <!-- Delivery Zones Table -->
      <v-table v-else density="comfortable">
        <thead>
          <tr>
            <th class="text-right">المنطقة</th>
            <th class="text-right">الدولة</th>
            <th class="text-right">رسوم التوصيل</th>
            <th class="text-right">الحالة</th>
            <th class="text-right">إجراءات</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="z in zones" :key="z.id">
            <td class="font-weight-bold text-navy">{{ z.name }}</td>
            <td>{{ z.country_code }}</td>
            <td>{{ z.delivery_fee ?? 'غير محدد' }}</td>
            <td>
              <v-chip size="x-small" :color="z.is_active ? 'success' : 'grey'" variant="tonal">
                {{ z.is_active ? 'مفعلة' : 'معطلة' }}
              </v-chip>
            </td>
            <td>
              <v-btn icon="mdi-pencil-outline" size="small" variant="text" color="primary" @click="openSimpleEdit(z)" />
              <v-btn icon="mdi-delete-outline" size="small" variant="text" color="error" @click="deleteSimple('zones', z.id)" />
            </td>
          </tr>
        </tbody>
      </v-table>
    </v-card>

    <!-- Order Details & Transition Dialog -->
    <v-dialog v-model="orderDialog" max-width="760">
      <v-card v-if="selectedOrder" rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-4">
          <div>
            <h2 class="text-h6 font-weight-black text-navy mb-0">طلب {{ selectedOrder.number }}</h2>
            <div class="text-caption text-grey">{{ formatDate(selectedOrder.created_at) }}</div>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="orderDialog = false" />
        </div>

        <v-row class="mb-4">
          <v-col cols="12" sm="6">
            <div class="text-caption text-grey-darken-1">العميل والهاتف</div>
            <div class="font-weight-bold">{{ selectedOrder.customer_name }} — {{ selectedOrder.phone }}</div>
          </v-col>
          <v-col cols="12" sm="6">
            <div class="text-caption text-grey-darken-1">العنوان ومنطقة التوصيل</div>
            <div class="text-body-2">{{ selectedOrder.zone_name }} — {{ selectedOrder.address_text }}</div>
          </v-col>
        </v-row>

        <v-table density="compact" class="border rounded mb-4">
          <thead>
            <tr>
              <th class="text-right">المنتج</th>
              <th class="text-right">الكمية</th>
              <th class="text-right">السعر</th>
              <th class="text-right">المجموع</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in selectedOrder.items" :key="item.id">
              <td>{{ item.product_name }}</td>
              <td>{{ item.quantity }}</td>
              <td>{{ item.unit_price }}</td>
              <td class="font-weight-bold">{{ item.line_total }}</td>
            </tr>
          </tbody>
        </v-table>

        <div class="d-flex flex-wrap justify-space-between align-center ga-3 pa-3 bg-grey-lighten-4 rounded mb-4">
          <div>
            <span class="text-caption text-grey-darken-1 me-2">حالة السداد:</span>
            <v-btn-toggle
              :model-value="selectedOrder.payment_status"
              density="compact"
              color="#059669"
              @update:model-value="updatePaymentStatus"
            >
              <v-btn value="unpaid" size="x-small">غير مدفوع</v-btn>
              <v-btn value="paid" size="x-small">مدفوع</v-btn>
              <v-btn value="refunded" size="x-small">مسترجع</v-btn>
            </v-btn-toggle>
          </div>
          <div class="text-h6 font-weight-black text-navy">
            الإجمالي: {{ selectedOrder.total }} {{ selectedOrder.currency_code }}
          </div>
        </div>

        <div v-if="allowedNextStatuses(selectedOrder.status).length > 0" class="border-t pt-4">
          <div class="text-subtitle-2 font-weight-bold text-navy mb-2">تغيير حالة الطلب</div>
          <v-text-field
            v-model="transitionNote"
            label="ملاحظة (اختياري)"
            variant="outlined"
            density="compact"
            class="mb-3"
          />
          <div class="d-flex flex-wrap ga-2">
            <v-btn
              v-for="next in allowedNextStatuses(selectedOrder.status)"
              :key="next.value"
              :color="statusColor(next.value)"
              size="small"
              :loading="saving"
              @click="transitionOrder(next.value)"
            >
              نقل إلى: {{ next.title }}
            </v-btn>
          </div>
        </div>
      </v-card>
    </v-dialog>

    <!-- Zone / Payment Method Dialog -->
    <v-dialog v-model="simpleDialog" max-width="500">
      <v-card rounded="lg" class="pa-5">
        <h2 class="text-h6 font-weight-black text-navy mb-4">
          {{ editingSimple ? 'تعديل' : 'إضافة جديد' }}
        </h2>
        <v-form @submit.prevent="saveSimple">
          <template v-if="activeTab === 'zones'">
            <v-text-field v-model="simpleForm.name" label="اسم المنطقة" variant="outlined" density="comfortable" required class="mb-3" />
            <v-row>
              <v-col cols="6">
                <v-text-field v-model="simpleForm.country_code" label="رمز الدولة (SA, YE...)" variant="outlined" density="comfortable" required />
              </v-col>
              <v-col cols="6">
                <v-text-field v-model="simpleForm.delivery_fee" type="number" step="0.01" label="رسوم التوصيل" variant="outlined" density="comfortable" />
              </v-col>
            </v-row>
            <v-switch v-model="simpleForm.is_active" label="مفعلة" color="#0096C7" hide-details />
          </template>
          <template v-else>
            <v-text-field v-model="simpleForm.name" label="اسم طريقة الدفع" variant="outlined" density="comfortable" required class="mb-3" />
            <v-select v-model="simpleForm.type" :items="paymentMethodTypes" label="النوع" variant="outlined" density="comfortable" class="mb-3" />
            <v-text-field v-model="simpleForm.account_number" label="رقم الحساب / المحفظة" variant="outlined" density="comfortable" class="mb-3" />
            <v-textarea v-model="simpleForm.instructions" label="تعليمات للعميل" rows="2" variant="outlined" density="comfortable" class="mb-2" />
            <v-switch v-model="simpleForm.is_active" label="مفعلة" color="#0096C7" hide-details />
          </template>
          <div class="d-flex justify-end ga-2 mt-5">
            <v-btn variant="text" @click="simpleDialog = false">إلغاء</v-btn>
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
import { useAdminOrdersStore } from '@/stores/adminOrders'

const route = useRoute()
const router = useRouter()
const ordersStore = useAdminOrdersStore()
const {
  loading,
  saving,
  error: errorMessage,
  orders,
  proofs,
  paymentMethods,
  zones,
  filters,
} = storeToRefs(ordersStore)

const validTabs = ['orders', 'proofs', 'paymentMethods', 'zones']
const activeTab = ref(validTabs.includes(String(route.query.tab)) ? String(route.query.tab) : 'orders')

const orderDialog = ref(false)
const selectedOrder = ref(null)
const transitionNote = ref('')

const simpleDialog = ref(false)
const editingSimple = ref(null)
const simpleForm = ref({})

const orderStatusOptions = [
  { title: 'جديد', value: 'new' },
  { title: 'مؤكد', value: 'confirmed' },
  { title: 'في الطريق', value: 'out_for_delivery' },
  { title: 'تم التسليم', value: 'delivered' },
  { title: 'ملغى', value: 'cancelled' },
]

const paymentMethodTypes = [
  { title: 'الدفع عند الاستلام', value: 'cod' },
  { title: 'محفظة / تحويل بنكي', value: 'wallet' },
  { title: 'ميسر (بطاقات)', value: 'moyasar' },
  { title: 'تمارا', value: 'tamara' },
  { title: 'تابي', value: 'tabby' },
]

function statusLabel(s) {
  return orderStatusOptions.find((o) => o.value === s)?.title || s
}

function statusColor(s) {
  const map = { new: 'info', confirmed: 'primary', out_for_delivery: 'warning', delivered: 'success', cancelled: 'error' }
  return map[s] || 'grey'
}

function paymentStatusLabel(s) {
  return s === 'paid' ? 'مدفوع' : s === 'refunded' ? 'مسترجع' : 'غير مدفوع'
}

function allowedNextStatuses(current) {
  const map = {
    new: [
      { title: 'مؤكد', value: 'confirmed' },
      { title: 'ملغى', value: 'cancelled' },
    ],
    confirmed: [
      { title: 'في الطريق', value: 'out_for_delivery' },
      { title: 'ملغى', value: 'cancelled' },
    ],
    out_for_delivery: [
      { title: 'تم التسليم', value: 'delivered' },
    ],
  }
  return map[current] || []
}

function formatDate(iso) {
  return iso ? new Date(iso).toLocaleString('ar-SA') : '—'
}

function loadOrders() {
  return ordersStore.fetchOrders()
}

function loadTab() {
  return ordersStore.fetchResource(activeTab.value)
}

function openOrderDetail(o) {
  selectedOrder.value = o
  transitionNote.value = ''
  orderDialog.value = true
}

async function transitionOrder(newStatus) {
  if (!selectedOrder.value) return
  selectedOrder.value = await ordersStore.transitionOrder(selectedOrder.value.id, {
    status: newStatus,
    note: transitionNote.value,
  })
}

async function updatePaymentStatus(newVal) {
  if (!selectedOrder.value || !newVal) return
  selectedOrder.value = await ordersStore.updatePaymentStatus(selectedOrder.value.id, newVal)
}

function reviewProof(id, statusVal) {
  return ordersStore.reviewProof(id, statusVal)
}

function openSimpleCreate() {
  editingSimple.value = null
  simpleForm.value = activeTab.value === 'zones'
    ? { country_code: 'SA', is_active: true, sort_order: 0 }
    : { type: 'wallet', is_active: true, sort_order: 0 }
  simpleDialog.value = true
}

function openSimpleEdit(item) {
  editingSimple.value = item
  simpleForm.value = { ...item }
  simpleDialog.value = true
}

async function saveSimple() {
  const resource = activeTab.value === 'zones' ? 'zones' : 'paymentMethods'
  await ordersStore.saveSimple(resource, editingSimple.value?.id, simpleForm.value)
  simpleDialog.value = false
}

async function deleteSimple(resource, id) {
  if (!window.confirm('هل أنت متأكد من الحذف؟')) return
  await ordersStore.deleteSimple(resource, id)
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

