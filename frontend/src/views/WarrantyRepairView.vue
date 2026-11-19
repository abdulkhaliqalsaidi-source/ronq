<template>
  <main class="site-container warranty-page py-6">
    <nav class="breadcrumbs mb-4">
      <router-link to="/">الرئيسية</router-link>
      <v-icon size="15">mdi-chevron-left</v-icon>
      <span>خدمات الضمان والصيانة (مِداد كير)</span>
    </nav>

    <!-- Hero Banner -->
    <section class="warranty-hero bg-navy text-white pa-6 pa-md-8 mb-8 border position-relative overflow-hidden">
      <div class="d-inline-flex align-center gap-2 bg-jarir-red px-3 py-1 text-caption font-weight-bold mb-3">
        <v-icon size="16">mdi-shield-check</v-icon>
        <span>مركز صيانة مِداد المعتمد (Midad Care)</span>
      </div>
      <h1 class="text-h4 text-md-h3 font-weight-black mb-3">ضمان المصنع وصيانة معتمدة لجميع أجهزتك</h1>
      <p class="text-subtitle-1 text-grey-lighten-2 max-w-700 mb-0">
        جميع الأجهزة الإلكترونية المباعة في متجر مِداد مشمولة بضمان الوكيل المعتمد لمدة سنتين على الأقل. يمكنك فتح تذكرة صيانة أو متابعة حالة جهازك برقم التذكرة ورقم الجوال.
      </p>
    </section>

    <!-- Tabs Header -->
    <div class="tabs-container bg-white border mb-6 d-flex">
      <button
        type="button"
        class="tab-btn flex-grow-1"
        :class="{ active: activeTab === 'track' }"
        @click="activeTab = 'track'"
      >
        <v-icon class="mr-2">mdi-magnify</v-icon>
        متابعة تذكرة صيانة سابقة
      </button>
      <button
        type="button"
        class="tab-btn flex-grow-1"
        :class="{ active: activeTab === 'new' }"
        @click="activeTab = 'new'"
      >
        <v-icon class="mr-2">mdi-wrench-outline</v-icon>
        تقديم طلب صيانة وضمان جديد
      </button>
    </div>

    <!-- Tab 1: Track Ticket -->
    <section v-if="activeTab === 'track'" class="track-tab jarir-card bg-white pa-6 pa-md-8 border">
      <h2 class="text-h6 font-weight-black text-navy mb-2">الاستعلام عن حالة الصيانة</h2>
      <p class="text-body-2 text-grey-darken-1 mb-6">أدخل رقم تذكرة الصيانة ورقم جوالك المسجل لتتبع مرحلة الإصلاح وموقع الاستلام.</p>

      <form class="lookup-form d-flex flex-column flex-sm-row gap-3 mb-6" @submit.prevent="trackTicket">
        <v-text-field
          v-model="trackQuery.ticket"
          label="رقم التذكرة (مثل: CARE-123456)"
          placeholder="CARE-..."
          variant="outlined"
          density="comfortable"
          dir="ltr"
          hide-details
        />
        <v-text-field
          v-model="trackQuery.phone"
          label="رقم الجوال المسجل"
          placeholder="0501234567"
          variant="outlined"
          density="comfortable"
          dir="ltr"
          hide-details
        />
        <v-btn
          type="submit"
          color="#D4070E"
          size="large"
          class="text-white font-weight-black rounded-0 px-8"
          :loading="tracking"
        >
          بحث وتتبع
        </v-btn>
      </form>

      <v-alert v-if="trackError" type="error" variant="tonal" class="mb-4" closable>{{ trackError }}</v-alert>

      <!-- Ticket Result Display -->
      <div v-if="ticketData" class="ticket-status-card pa-6 border bg-grey-lighten-5">
        <div class="d-flex flex-wrap justify-space-between align-center mb-4 pb-3 border-b">
          <div>
            <span class="text-caption text-grey-darken-1">رقم التذكرة: </span>
            <strong class="font-mono text-h6 text-navy" dir="ltr">{{ ticketData.ticket_number }}</strong>
          </div>
          <v-chip color="primary" variant="flat" class="font-weight-bold">
            {{ ticketData.status_display }}
          </v-chip>
        </div>

        <!-- Status Pipeline -->
        <div class="pipeline-track mb-6">
          <div class="pipe-step" :class="{ completed: isStepCompleted(1), current: ticketData.status === 'received' }">
            <div class="step-circle"><v-icon size="16">mdi-package-down</v-icon></div>
            <div class="step-label">تم الاستلام</div>
          </div>
          <div class="pipe-line" :class="{ filled: isStepCompleted(2) }" />
          <div class="pipe-step" :class="{ completed: isStepCompleted(2), current: ticketData.status === 'in_inspection' }">
            <div class="step-circle"><v-icon size="16">mdi-magnify-scan</v-icon></div>
            <div class="step-label">فحص الفني</div>
          </div>
          <div class="pipe-line" :class="{ filled: isStepCompleted(3) }" />
          <div class="pipe-step" :class="{ completed: isStepCompleted(3), current: ticketData.status === 'repairing' }">
            <div class="step-circle"><v-icon size="16">mdi-wrench</v-icon></div>
            <div class="step-label">قيد الإصلاح</div>
          </div>
          <div class="pipe-line" :class="{ filled: isStepCompleted(4) }" />
          <div class="pipe-step" :class="{ completed: isStepCompleted(4), current: ticketData.status === 'ready' }">
            <div class="step-circle"><v-icon size="16">mdi-check-all</v-icon></div>
            <div class="step-label">جاهز للاستلام</div>
          </div>
        </div>

        <div class="specs-grid text-body-2 mb-4">
          <div class="spec-row py-2 border-b d-flex justify-space-between">
            <span class="text-grey-darken-1">الجهاز:</span>
            <strong class="text-navy">{{ ticketData.device_name }}</strong>
          </div>
          <div class="spec-row py-2 border-b d-flex justify-space-between">
            <span class="text-grey-darken-1">الرقم التسلسلي / IMEI:</span>
            <span class="font-mono" dir="ltr">{{ ticketData.serial_imei }}</span>
          </div>
          <div class="spec-row py-2 border-b d-flex justify-space-between">
            <span class="text-grey-darken-1">حالة الضمان:</span>
            <span :class="ticketData.is_covered_under_warranty ? 'text-success font-weight-bold' : 'text-grey-darken-2'">
              {{ ticketData.is_covered_under_warranty ? 'مشمول بضمان جرير المجاني' : 'خارج الضمان (صيانة مدفوعة)' }}
            </span>
          </div>
          <div v-if="ticketData.branch_name" class="spec-row py-2 border-b d-flex justify-space-between">
            <span class="text-grey-darken-1">معرض الاستلام المخصص:</span>
            <strong class="text-navy">{{ ticketData.branch_name }}</strong>
          </div>
          <div v-if="ticketData.technician_notes" class="spec-row py-2 d-flex flex-column gap-1">
            <span class="text-grey-darken-1">تقرير المهندس الفني:</span>
            <p class="mb-0 text-navy bg-white pa-3 border">{{ ticketData.technician_notes }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Tab 2: New Ticket -->
    <section v-else class="new-ticket-tab jarir-card bg-white pa-6 pa-md-8 border">
      <div v-if="createdTicket" class="created-success text-center py-6">
        <v-icon size="64" color="#059669" class="mb-3">mdi-check-circle-outline</v-icon>
        <h2 class="text-h5 font-weight-black text-navy mb-2">تم تسجيل تذكرة الصيانة بنجاح</h2>
        <p class="text-body-1 text-grey-darken-2 mb-4">
          رقم تذكرتك المعتمد هو:
        </p>
        <div class="d-inline-block pa-4 bg-grey-lighten-4 border font-mono text-h5 font-weight-black text-jarir-red mb-4" dir="ltr">
          {{ createdTicket.ticket_number }}
        </div>
        <p class="text-body-2 text-grey-darken-1 max-w-600 mx-auto mb-6">
          يرجى التوجه إلى قسم خدمة العملاء في معرض مِداد المختار لتسليم جهازك مع إبراز رقم التذكرة لموظف الاستقبال.
        </p>
        <v-btn color="#1A2330" class="text-white rounded-0" @click="createdTicket = null">
          تسجيل طلب صيانة آخر
        </v-btn>
      </div>

      <div v-else>
        <h2 class="text-h6 font-weight-black text-navy mb-2">تسجيل جهاز للصيانة أو فحص الضمان</h2>
        <p class="text-body-2 text-grey-darken-1 mb-6">يرجى إدخال بيانات الجهاز والعطل بدقة لتسريع عملية الفحص وتجهيز قطع الغيار الأصلية.</p>

        <v-form @submit.prevent="submitNewTicket">
          <div class="form-grid mb-4">
            <v-text-field
              v-model="newTicketForm.customer_name"
              label="اسم العميل *"
              variant="outlined"
              density="comfortable"
              :rules="[v => !!v || 'الاسم مطلوب']"
            />
            <v-text-field
              v-model="newTicketForm.customer_phone"
              label="رقم الجوال *"
              placeholder="0501234567"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'رقم الجوال مطلوب']"
            />
            <v-text-field
              v-model="newTicketForm.device_name"
              label="اسم وموديل الجهاز *"
              placeholder="مثال: iPhone 15 Pro أو لابتوب Lenovo Legion"
              variant="outlined"
              density="comfortable"
              :rules="[v => !!v || 'اسم الجهاز مطلوب']"
            />
            <v-text-field
              v-model="newTicketForm.serial_imei"
              label="الرقم التسلسلي أو IMEI (15 رقماً) *"
              placeholder="35XXXXXXXXXXXXX"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'الرقم التسلسلي مطلوب']"
            />
          </div>

          <div class="mb-4">
            <v-textarea
              v-model="newTicketForm.fault_description"
              label="وصف المشكلة أو العطل بالتفصيل *"
              placeholder="مثال: الشاشة ترمش فجأة بعد التحديث الأخير، أو البطارية لا تشحن..."
              variant="outlined"
              rows="3"
              :rules="[v => !!v || 'وصف العطل مطلوب']"
            />
          </div>

          <div class="mb-4">
            <v-checkbox
              v-model="newTicketForm.is_covered_under_warranty"
              label="الجهاز تم شراؤه من مكتبة جرير ومشمول بالضمان الساري لمدة سنتين"
              color="#D4070E"
              hide-details
            />
          </div>

          <v-alert v-if="createError" type="error" variant="tonal" class="mb-4" closable>{{ createError }}</v-alert>

          <v-btn
            type="submit"
            color="#D4070E"
            size="large"
            block
            class="text-white font-weight-black rounded-0"
            :loading="submittingTicket"
          >
            تأكيد تسجيل التذكرة
          </v-btn>
        </v-form>
      </div>
    </section>
  </main>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { repairsApi } from '@/api'

onMounted(() => {
  document.title = 'خدمات الضمان والصيانة — مكتبة جرير'
})

const activeTab = ref('track')

const trackQuery = reactive({
  ticket: '',
  phone: '',
})
const tracking = ref(false)
const ticketData = ref(null)
const trackError = ref('')

const newTicketForm = reactive({
  customer_name: '',
  customer_phone: '',
  device_name: '',
  serial_imei: '',
  fault_description: '',
  is_covered_under_warranty: true,
})
const submittingTicket = ref(false)
const createdTicket = ref(null)
const createError = ref('')

async function trackTicket() {
  if (!trackQuery.ticket || !trackQuery.phone) {
    trackError.value = 'يرجى إدخال رقم التذكرة ورقم الجوال'
    return
  }
  tracking.value = true
  trackError.value = ''
  ticketData.value = null
  try {
    const res = await repairsApi.trackTicket({
      ticket: trackQuery.ticket.trim(),
      phone: trackQuery.phone.trim(),
    })
    ticketData.value = res.data
  } catch (err) {
    console.error('Failed to track repair ticket', err)
    trackError.value = err.response?.data?.detail || 'لم يتم العثور على تذكرة مطابقة للبيانات المدخلة.'
  } finally {
    tracking.value = false
  }
}

async function submitNewTicket() {
  if (!newTicketForm.customer_name || !newTicketForm.customer_phone || !newTicketForm.device_name || !newTicketForm.serial_imei) {
    createError.value = 'يرجى إكمال جميع الحقول المطلوبة'
    return
  }
  submittingTicket.value = true
  createError.value = ''
  try {
    const res = await repairsApi.createTicket(newTicketForm)
    createdTicket.value = res.data
  } catch (err) {
    console.error('Failed to create repair ticket', err)
    createError.value = err.response?.data?.detail || 'حدث خطأ أثناء تسجيل التذكرة.'
  } finally {
    submittingTicket.value = false
  }
}

function isStepCompleted(step) {
  if (!ticketData.value) return false
  const statusLevels = {
    received: 1,
    in_inspection: 2,
    repairing: 3,
    ready: 4,
    closed: 5,
  }
  const currentLevel = statusLevels[ticketData.value.status] || 1
  return currentLevel >= step
}
</script>

<style scoped>
.warranty-page {
  max-width: 1100px;
}
.breadcrumbs {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #64748b;
}
.breadcrumbs a {
  color: #64748b;
  text-decoration: none;
}
.breadcrumbs a:hover {
  color: #D4070E;
}
.bg-navy {
  background-color: #1A2330 !important;
}
.bg-jarir-red {
  background-color: #D4070E !important;
}
.text-jarir-red {
  color: #D4070E !important;
}
.text-navy {
  color: #1A2330 !important;
}
.max-w-700 {
  max-width: 700px;
}
.max-w-600 {
  max-width: 600px;
}
.tabs-container {
  overflow: hidden;
}
.tab-btn {
  padding: 14px 20px;
  font-weight: 700;
  font-size: 15px;
  color: #64748b;
  background: #f8fafc;
  border: none;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
}
.tab-btn.active {
  background: #ffffff;
  color: #D4070E;
  border-bottom: 3px solid #D4070E;
}
.pipeline-track {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
}
.pipe-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
}
.pipe-step.completed {
  color: #1A2330;
}
.pipe-step.current {
  color: #D4070E;
}
.step-circle {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
}
.pipe-step.completed .step-circle {
  background: #1A2330;
  color: #ffffff;
}
.pipe-step.current .step-circle {
  background: #D4070E;
  color: #ffffff;
}
.pipe-line {
  flex-grow: 1;
  height: 3px;
  background: #e2e8f0;
  margin: 0 8px;
}
.pipe-line.filled {
  background: #1A2330;
}
.form-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}
</style>
