<template>
  <div class="site-container py-10 order-success-page" id="order-success-page">
    <div class="success-card-wrap mx-auto text-center">
      <!-- Success Icon -->
      <div class="d-inline-flex pa-3 rounded-circle bg-green-lighten-5 mb-4">
        <v-icon size="64" color="#059669">mdi-check-circle</v-icon>
      </div>

      <h1 class="text-h5 font-weight-black mb-2 text-navy">تم تأكيد استلام طلبك بنجاح!</h1>
      <p class="text-body-1 text-grey-darken-1 mb-6">
        شكراً لتسوقك من متجر مِداد. سنقوم بتجهيز مشترياتك وإرسال تحديثات الحالة إليك فوراً.
      </p>

      <!-- Order Number Display Card -->
      <div class="jarir-card pa-5 mb-6 bg-white border-2 border-dashed">
        <div class="text-caption text-grey-darken-1 mb-1 font-weight-bold">رقم الطلب الرسمي</div>
        <div class="text-h4 font-weight-black text-jarir-red letter-spacing-1">{{ orderNumber }}</div>
        <div class="text-caption text-grey-darken-2 mt-2">
          احتفظ برقم الطلب لتتبع شحنتك أو للاستفسار لدى خدمة العملاء أو عند الاستلام من المعرض.
        </div>
      </div>

      <!-- Branch Pickup PIN Box (if Click & Collect) -->
      <div v-if="isPickup || pickupPin" class="pickup-pin-card jarir-card pa-5 mb-6 bg-amber-lighten-5 border-amber">
        <div class="d-flex align-center justify-center gap-2 mb-2">
          <v-icon size="24" color="#d97706">mdi-storefront</v-icon>
          <span class="text-subtitle-2 font-weight-black text-navy">رمز استلام الطلب من المعرض (PIN)</span>
        </div>
        <div class="pickup-pin-number text-h3 font-weight-black text-navy letter-spacing-2 my-2">
          {{ pickupPin || '—' }}
        </div>
        <p class="text-caption text-grey-darken-3 mb-0">
          المعرض المختار: <strong>{{ pickupBranchName || 'معرض مِداد الرئيسي' }}</strong>.<br />
          يُرجى إبراز هذا الرمز مع الهوية الوطنية / الإقامة لموظف الكاشير عند الاستلام.
        </p>
      </div>

      <!-- ZATCA Phase 1 Tax Invoice Preview -->
      <div v-if="invoice" class="invoice-box jarir-card bg-white pa-5 mb-6 text-start">
        <div class="d-flex justify-space-between align-center border-b pb-3 mb-4">
          <div>
            <h3 class="text-subtitle-1 font-weight-black text-navy mb-0">الفاتورة الضريبية المبسطة</h3>
            <span class="text-caption text-grey">متوافقة مع هيئة الزكاة والضريبة والجمارك (ZATCA)</span>
          </div>
          <v-btn
            color="#1A2330"
            variant="outlined"
            size="small"
            class="font-weight-bold"
            prepend-icon="mdi-file-pdf-box"
            :href="`/api/v1/orders/${orderNumber}/invoice/pdf/`"
            target="_blank"
          >
            تحميل الفاتورة PDF
          </v-btn>
        </div>

        <div class="d-flex flex-column flex-sm-row justify-space-between align-sm-center gap-4">
          <div class="invoice-meta text-caption text-grey-darken-2 flex-1">
            <div class="mb-1">المورد: <strong>{{ invoice.seller_name }}</strong></div>
            <div class="mb-1">الرقم الضريبي: <strong>{{ invoice.vat_registration_number }}</strong></div>
            <div class="mb-1">التاريخ: <strong>{{ formatDate(invoice.created_at) }}</strong></div>
            <div class="mb-1">مبلغ الضريبة (15%): <strong class="text-navy">{{ formatPrice(invoice.vat_amount) }}</strong></div>
            <div class="text-body-2 font-weight-black text-jarir-red mt-2">
              الإجمالي النهائي: {{ formatPrice(invoice.total) }}
            </div>
          </div>

          <!-- ZATCA QR Code Display -->
          <div v-if="invoice.zatca_qr_base64" class="zatca-qr-area text-center">
            <div class="qr-placeholder jarir-card pa-2 bg-grey-lighten-4 d-inline-block">
              <v-icon size="64" color="#1A2330">mdi-qrcode-scan</v-icon>
            </div>
            <div class="text-caption text-grey mt-1">رمز ZATCA المشفر</div>
          </div>
        </div>
      </div>

      <!-- Action Buttons -->
      <div class="actions-stack d-flex flex-column gap-3 mb-4">
        <!-- WhatsApp confirmation button -->
        <v-btn
          v-if="whatsappLink"
          :href="whatsappLink"
          target="_blank"
          color="#25D366"
          size="large"
          block
          class="text-white font-weight-bold shadow-sm"
          prepend-icon="mdi-whatsapp"
          id="whatsapp-confirm-btn"
          elevation="0"
        >
          تأكيد واستلام التحديثات عبر واتساب
        </v-btn>

        <!-- Track order button -->
        <v-btn
          variant="outlined"
          color="#1A2330"
          block
          size="large"
          class="font-weight-bold jarir-btn-outline"
          :to="`/track?number=${orderNumber}`"
          id="track-order-btn"
        >
          <v-icon start icon="mdi-truck-delivery-outline" />
          تتبع مسار الطلب
        </v-btn>

        <!-- Continue Shopping -->
        <v-btn variant="text" color="grey-darken-2" to="/category/all" id="continue-shopping-btn">
          مواصلة التسوق في كتالوج جرير
        </v-btn>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useCheckoutStore } from '@/stores/checkout'
import { useCatalogStore } from '@/stores/catalog'
import { ordersApi } from '@/api'
import { formatCurrency } from '@/utils/currency'

const route = useRoute()
const checkoutStore = useCheckoutStore()
const catalogStore = useCatalogStore()

const orderNumber = computed(() => route.params.number)
const invoice = ref(null)

const order = computed(() => {
  return checkoutStore.completedOrder?.number === orderNumber.value ? checkoutStore.completedOrder : null
})

const isPickup = computed(() => order.value?.fulfillment_type === 'pickup')
const pickupPin = computed(() => order.value?.pickup_pin || '')
const pickupBranchName = computed(() => order.value?.pickup_branch_name || '')

const whatsappLink = computed(() => {
  if (!order.value) return null
  return checkoutStore.buildWhatsAppLink(order.value)
})

function formatPrice(val) {
  return formatCurrency(val, catalogStore.storeSettings?.currency)
}

function formatDate(iso) {
  if (!iso) return ''
  try {
    return new Date(iso).toLocaleString('ar-SA', { dateStyle: 'medium', timeStyle: 'short' })
  } catch {
    return iso
  }
}

async function loadInvoice() {
  if (!orderNumber.value) return
  try {
    const res = await ordersApi.getInvoice(orderNumber.value)
    invoice.value = res.data
  } catch {
    // If invoice endpoint not reachable or order not paid, ignore silently
  }
}

onMounted(() => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
  loadInvoice()
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}
.letter-spacing-1 {
  letter-spacing: 1px;
}
.letter-spacing-2 {
  letter-spacing: 3px;
}

.success-card-wrap {
  max-width: 620px;
}

.border-amber {
  border: 1px solid #f59e0b;
}

.zatca-qr-area {
  min-width: 100px;
}
</style>
