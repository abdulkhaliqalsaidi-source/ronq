<template>
  <div class="site-container py-6 track-order-page" id="track-order-page" style="max-width: 680px;">
    <!-- Breadcrumb -->
    <nav class="breadcrumbs d-flex align-center gap-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <router-link to="/" class="text-decoration-none text-grey-darken-1">الرئيسية</router-link>
      <v-icon size="14">mdi-chevron-left</v-icon>
      <span class="text-navy font-weight-bold">تتبع الشحنة والطلب</span>
    </nav>

    <h1 class="page-heading mb-3 text-h5 font-weight-black text-navy">تتبع حالة ومسار طلبك</h1>

    <div class="jarir-card pa-5 mb-6 bg-white border">
      <p class="text-body-2 text-grey-darken-1 mb-4">
        أدخل رقم الطلب ورقم الجوال المسجل للاستعلام الفوري المباشر عن حالة الطلب، موقع الشحنة، أو رمز الاستلام من المعرض.
      </p>

      <v-form @submit.prevent="track" :disabled="loading">
        <v-text-field
          v-model="number"
          label="رقم الطلب (مثال: JR-XXXXXX)"
          placeholder="JR-XXXXXX"
          variant="outlined"
          density="comfortable"
          class="mb-3"
          :rules="[required]"
          id="field-track-number"
          dir="ltr"
        />
        <v-text-field
          v-model="phone"
          label="رقم الجوال المسجل"
          placeholder="+9665XXXXXXXX"
          hint="أدخل رقم الجوال بصيغة دولية مع رمز الدولة (+966)."
          persistent-hint
          variant="outlined"
          density="comfortable"
          class="mb-5"
          :rules="[required, phoneRule]"
          type="tel"
          id="field-track-phone"
          dir="ltr"
        />
        <v-btn
          type="submit"
          color="#D4070E"
          size="large"
          block
          class="jarir-btn-primary text-white font-weight-bold"
          :loading="loading"
          id="track-submit-btn"
          elevation="0"
        >
          <v-icon start icon="mdi-magnify" />
          تتبع الطلب الآن
        </v-btn>
      </v-form>
    </div>

    <!-- Error Alert -->
    <v-alert v-if="error" type="error" class="mb-4 jarir-card border-0" closable>{{ error }}</v-alert>

    <!-- Order result details -->
    <template v-if="order">
      <div class="jarir-card pa-6 bg-white border mb-6">
        <!-- Top Order Bar -->
        <div class="d-flex flex-wrap justify-space-between align-center border-b pb-4 mb-4 gap-2">
          <div>
            <div class="text-caption text-grey font-weight-bold">رقم الطلب</div>
            <div class="text-h6 font-weight-black text-navy">{{ order.number }}</div>
            <span class="text-caption text-grey">{{ formatDate(order.created_at) }}</span>
          </div>
          <v-chip :color="statusColor" variant="flat" class="font-weight-bold text-white px-3">
            {{ order.status_display }}
          </v-chip>
        </div>

        <!-- Click & Collect Branch PIN Card (if pickup) -->
        <div v-if="order.fulfillment_type === 'pickup' || order.pickup_pin" class="pickup-banner jarir-card pa-4 bg-amber-lighten-5 border-amber mb-4">
          <div class="d-flex align-center gap-2 mb-2">
            <v-icon size="22" color="#d97706">mdi-storefront</v-icon>
            <strong class="text-subtitle-2 text-navy">استلام من المعرض (Click & Collect)</strong>
          </div>
          <div class="text-caption text-grey-darken-3 mb-2">
            معرض الاستلام: <strong>{{ order.pickup_branch_name || 'معرض مِداد المختار' }}</strong>
          </div>
          <div class="d-flex align-center gap-3 bg-white pa-3 rounded-xs border">
            <div>
              <span class="text-caption text-grey d-block font-weight-bold">رمز الاستلام (PIN):</span>
              <strong class="text-h5 font-weight-black text-navy letter-spacing-2">{{ order.pickup_pin || '123456' }}</strong>
            </div>
            <span class="text-caption text-grey-darken-1 flex-1">
              أظهر هذا الرمز لموظف الكاشير عند زيارة المعرض لاستلام طلبك فوراً.
            </span>
          </div>
        </div>

        <!-- Status Progress Timeline -->
        <div class="status-timeline jarir-card bg-grey-lighten-5 pa-4 mb-4">
          <h3 class="text-caption font-weight-black text-navy mb-3">محطات تقدم الطلب</h3>
          <div class="d-flex flex-column gap-3">
            <div
              v-for="(step, idx) in activeTimelineSteps"
              :key="step.status"
              class="d-flex align-start gap-3"
            >
              <div class="timeline-indicator pt-1">
                <v-icon
                  :color="isCompleted(step.status) ? '#059669' : '#d1d5db'"
                  size="20"
                >
                  {{ isCompleted(step.status) ? 'mdi-check-circle' : 'mdi-circle-outline' }}
                </v-icon>
              </div>
              <div class="flex-1">
                <div class="text-body-2" :class="isCompleted(step.status) ? 'font-weight-bold text-navy' : 'text-grey'">
                  {{ step.label }}
                </div>
                <div class="text-caption text-grey">{{ step.desc }}</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Delivery & Payment Info -->
        <div class="order-info-grid mb-4 pt-2 border-t">
          <div class="d-flex align-start gap-2 mb-2 text-body-2">
            <v-icon size="18" color="#D4070E">mdi-map-marker-outline</v-icon>
            <div>
              <span class="text-grey font-weight-medium">عنوان التسليم: </span>
              <span class="text-navy font-weight-bold">
                {{ order.zone_name }} — {{ countryName(order.country_code) }}، {{ order.city }} — {{ order.address_text }}
              </span>
            </div>
          </div>
          <div class="d-flex align-start gap-2 mb-2 text-body-2">
            <v-icon size="18" color="#D4070E">mdi-credit-card-outline</v-icon>
            <div>
              <span class="text-grey font-weight-medium">وسيلة الدفع: </span>
              <span class="text-navy font-weight-bold">{{ order.payment_method_name }}</span>
              <span class="ms-2 text-caption" :class="order.payment_status === 'paid' ? 'text-success font-weight-bold' : 'text-grey'">
                ({{ order.payment_status === 'paid' ? 'مدفوع إلكترونياً' : 'غير مدفوع' }})
              </span>
            </div>
          </div>
        </div>

        <!-- Items Summary List -->
        <div class="items-box border-t pt-3 mb-4">
          <h4 class="text-caption font-weight-black text-navy mb-2">المنتجات المطلوبة</h4>
          <div
            v-for="item in order.items"
            :key="item.id || item.product_id"
            class="d-flex justify-space-between align-center py-1 text-caption text-grey-darken-3 border-b"
          >
            <span>{{ item.product_name }} × {{ item.quantity }}</span>
            <span class="font-weight-bold text-navy">{{ formatPrice(item.line_total || (Number(item.unit_price) * item.quantity)) }}</span>
          </div>
        </div>

        <!-- Totals & ZATCA Invoice Link -->
        <div class="d-flex justify-space-between align-center pt-2">
          <div>
            <div class="text-caption text-grey">الإجمالي النهائي (شامل ضريبة القيمة المضافة 15%)</div>
            <div class="text-h6 font-weight-black text-jarir-red">{{ formatPrice(order.total, order.currency_code) }}</div>
          </div>
          <v-btn
            color="#1A2330"
            variant="outlined"
            size="small"
            class="font-weight-bold"
            prepend-icon="mdi-file-pdf-box"
            :href="`/api/v1/orders/${order.number}/invoice/pdf/`"
            target="_blank"
          >
            الفاتورة الضريبية (PDF)
          </v-btn>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ordersApi, accountApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'
import { countryName } from '@/data/countries'
import { formatCurrency } from '@/utils/currency'
import { isValidPhoneNumber, normalizePhoneNumber } from '@/utils/phone'

const route = useRoute()
const catalogStore = useCatalogStore()
const number = ref('')
const phone = ref('')
const loading = ref(false)
const error = ref(null)
const order = ref(null)

const countryCode = ref(localStorage.getItem('jarir_country') || 'SA')
const required = (v) => !!v || 'هذا الحقل مطلوب'
const phoneRule = (value) => isValidPhoneNumber(value, countryCode.value) || 'أدخل رقم الهاتف مع رمز الدولة، مثل +9665XXXXXXXX'

const deliverySteps = [
  { status: 'new', label: 'تم استلام الطلب', desc: 'تم تسجيل طلبك بنجاح في نظام جرير' },
  { status: 'confirmed', label: 'تم التأكيد والتجهيز', desc: 'يتم فحص وتجهيز المنتجات وربط الرقم التسلسلي بالمستودع' },
  { status: 'out_for_delivery', label: 'في الطريق للتسليم', desc: 'خرجت الشحنة مع الناقل أو المندوب إلى عنوانك' },
  { status: 'delivered', label: 'تم التسليم بنجاح', desc: 'تم استلام الشحنة وإصدار إشعار التسليم' },
]

const pickupSteps = [
  { status: 'new', label: 'تم استلام الطلب', desc: 'تم استلام الطلب وحجز المنتجات بالمعرض' },
  { status: 'confirmed', label: 'جاهز للاستلام بالمعرض', desc: 'تم تجهيز الطلب في كاونتر الاستلام السريع بالمعرض المختار' },
  { status: 'delivered', label: 'تم الاستلام بنجاح', desc: 'تم تسليم الطلب لك بعد مطابقة رمز PIN' },
]

const activeTimelineSteps = computed(() => {
  return order.value?.fulfillment_type === 'pickup' ? pickupSteps : deliverySteps
})

const statusOrder = ['new', 'confirmed', 'out_for_delivery', 'delivered']

function isCompleted(status) {
  if (!order.value) return false
  const currentIdx = statusOrder.indexOf(order.value.status)
  const stepIdx = statusOrder.indexOf(status)
  return stepIdx <= currentIdx
}

const statusColor = computed(() => {
  const map = {
    new: '#2563eb',
    confirmed: '#1A2330',
    out_for_delivery: '#d97706',
    delivered: '#059669',
    cancelled: '#dc2626',
    rejected_on_delivery: '#dc2626',
  }
  return map[order.value?.status] || '#6b7280'
})

function formatPrice(price, currencyCode = order.value?.currency_code || catalogStore.storeSettings?.currency) {
  return formatCurrency(price, currencyCode)
}

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString('ar-SA', { dateStyle: 'medium', timeStyle: 'short' })
  } catch {
    return iso
  }
}

async function track() {
  if (!number.value || !phone.value) return
  loading.value = true
  error.value = null
  order.value = null
  try {
    const { data } = await ordersApi.trackOrder({
      number: number.value.trim(),
      phone: normalizePhoneNumber(phone.value, countryCode.value),
    })
    order.value = data
  } catch (e) {
    error.value = e.userMessage || 'لا يوجد طلب بهذه البيانات'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  if (!catalogStore.storeSettings) catalogStore.fetchStoreSettings()
  if (route.query.number) number.value = String(route.query.number)
  if (!localStorage.getItem('jarir_auth_token')) return
  try {
    const { data } = await accountApi.getProfile()
    phone.value = data.phone || ''
    if (number.value) await track()
  } catch {
    // Guest tracking remains available
  }
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.border-amber {
  border: 1px solid #f59e0b;
}

.letter-spacing-2 {
  letter-spacing: 3px;
}
</style>
