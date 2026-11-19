<template>
  <div class="site-container py-6 checkout-page" id="checkout-page">
    <div class="d-flex align-center gap-2 mb-4">
      <router-link to="/cart" class="text-caption text-grey-darken-1 text-decoration-none">
        <v-icon size="16">mdi-arrow-right</v-icon> العودة للسلة
      </router-link>
      <span class="text-grey">•</span>
      <h1 class="page-heading mb-0 text-h5 font-weight-black text-navy">إتمام الطلب والدفع الآمن</h1>
    </div>

    <!-- Empty Cart Alert -->
    <v-alert v-if="cartStore.isEmpty" type="warning" class="mb-4 jarir-card border-0">
      سلتك فارغة حالياً.
      <v-btn variant="text" to="/category/all" size="small" class="font-weight-bold">تسوق الآن</v-btn>
    </v-alert>

    <v-form v-else ref="formRef" @submit.prevent="submit" :disabled="checkoutStore.submitting">
      <!-- 2-Column Responsive Layout -->
      <div class="checkout-grid">
        <!-- Main Form Column (Right) -->
        <div class="checkout-main-col">
          <!-- Notice Header -->
          <div class="jarir-card bg-blue-grey-lighten-5 pa-3 mb-4 d-flex align-center gap-2 text-caption">
            <v-icon icon="mdi-shield-lock-outline" color="#059669" size="20" />
            <span class="text-navy font-weight-medium">
              جميع معاملات الدفع والبيانات الشخصية مشفرة ومحمية وفق أعلى معايير الأمان المصرفية وهيئة الزكاة والضريبة والجمارك (ZATCA).
            </span>
          </div>

          <!-- Yemen International Shipping Alert -->
          <div v-if="form.country_code === 'YE'" class="jarir-card bg-amber-lighten-5 border pa-3 mb-4 d-flex align-center gap-3">
            <v-icon icon="mdi-truck-delivery" color="#b45309" size="28" />
            <div class="text-caption text-navy">
              <strong>الشحن الدولي إلى الجمهورية اليمنية 🇾🇪:</strong>
              التوصيل خلال 7–21 يوم عمل عبر ناقلي الشحن الدوليين المعتمدين (DHL Express و Aramex International). الرسوم الجمركية المحلية (إن قُررت) يدفعها المستلم عند الاستلام.
            </div>
          </div>

          <!-- Step 1: Customer Info -->
          <div class="jarir-card pa-5 bg-white mb-4">
            <div class="d-flex align-center gap-2 mb-3 pb-2 border-b">
              <span class="step-num bg-navy text-white">1</span>
              <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">بيانات العميل</h2>
            </div>
            <CheckoutCustomerSection
              v-model:customer-name="form.customer_name"
              v-model:phone="form.phone"
              :required-rule="rules.required"
              :phone-rule="rules.phone"
            />
          </div>

          <!-- Step 2: Fulfillment & Delivery Type -->
          <div class="jarir-card pa-5 bg-white mb-4">
            <div class="d-flex align-center gap-2 mb-3 pb-2 border-b">
              <span class="step-num bg-navy text-white">2</span>
              <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">طريقة الاستلام والتوصيل</h2>
            </div>

            <!-- Fulfillment Toggle: Delivery vs Branch Pickup -->
            <div class="fulfillment-selector d-flex gap-3 mb-4">
              <button
                type="button"
                class="fulfillment-btn flex-1 pa-3 text-center jarir-card"
                :class="{ active: form.fulfillment_type === 'delivery' }"
                @click="form.fulfillment_type = 'delivery'"
              >
                <v-icon size="24" :color="form.fulfillment_type === 'delivery' ? '#0096C7' : '#6b7280'">
                  mdi-truck-fast-outline
                </v-icon>
                <div class="font-weight-bold text-body-2 mt-1">توصيل للمنزل أو العمل</div>
                <div class="text-caption text-grey">شحن سريع لجميع مدن المملكة</div>
              </button>

              <button
                type="button"
                class="fulfillment-btn flex-1 pa-3 text-center jarir-card"
                :class="{ active: form.fulfillment_type === 'pickup' }"
                @click="form.fulfillment_type = 'pickup'"
              >
                <v-icon size="24" :color="form.fulfillment_type === 'pickup' ? '#0096C7' : '#6b7280'">
                  mdi-storefront-outline
                </v-icon>
                <div class="font-weight-bold text-body-2 mt-1">استلام من المعرض (مجاناً)</div>
                <div class="text-caption text-success font-weight-bold">جاهز خلال ساعتين (67 فرعاً)</div>
              </button>
            </div>

            <!-- Delivery Details View -->
            <div v-if="form.fulfillment_type === 'delivery'">
              <CheckoutDeliverySection
                v-model:country-code="form.country_code"
                v-model:city="form.city"
                v-model:region="form.region"
                v-model:postal-code="form.postal_code"
                v-model:zone-id="form.zone_id"
                v-model:address-text="form.address_text"
                v-model:landmark="form.landmark"
                :countries="countryOptions"
                :zones="countryZones"
                :delivery-fee="checkoutStore.deliveryFee"
                :currency="currency"
                :is-loading="zonesLoading"
                :required-rule="rules.required"
              />
            </div>

            <!-- Click & Collect Branch Picker View -->
            <div v-else class="branch-pickup-section">
              <div class="text-caption font-weight-bold text-navy mb-2">اختر معرض مِداد للاستلام:</div>
              <v-select
                v-model="form.pickup_branch_id"
                :items="branchOptions"
                item-title="title"
                item-value="id"
                density="compact"
                variant="outlined"
                placeholder="ابحث عن المعرض أو المدينة..."
                :rules="[rules.requiredPickup]"
                class="mb-3"
              />
              <div v-if="selectedBranchInfo" class="selected-branch-card pa-3 bg-grey-lighten-4 rounded-xs border">
                <div class="font-weight-bold text-body-2 text-navy mb-1">{{ selectedBranchInfo.name }}</div>
                <div class="text-caption text-grey-darken-2 mb-1">
                  <v-icon size="14">mdi-map-marker</v-icon> {{ selectedBranchInfo.address || selectedBranchInfo.city }}
                </div>
                <div class="text-caption text-grey">
                  <v-icon size="14">mdi-clock-outline</v-icon> ساعات العمل: السبت - الخميس: 9:00 ص - 11:00 م | الجمعة: 4:00 م - 11:00 م
                </div>
              </div>
            </div>
          </div>

          <!-- Step 3: Payment Method -->
          <div class="jarir-card pa-5 bg-white mb-4">
            <div class="d-flex align-center gap-2 mb-3 pb-2 border-b">
              <span class="step-num bg-navy text-white">3</span>
              <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">وسيلة الدفع</h2>
            </div>

            <CheckoutPaymentSection
              v-model:payment-method-id="form.payment_method_id"
              v-model:reference-number="form.reference_number"
              v-model:receipt-image="form.receipt_image"
              :methods="paymentMethods"
              :selected-method="checkoutStore.selectedPaymentMethod"
              :is-wallet-payment="checkoutStore.isWalletPayment"
              :required-rule="rules.required"
              @copy-account="copyAccountNumber"
            />
          </div>

          <!-- Notes -->
          <div class="jarir-card mb-4 pa-4 bg-white">
            <v-textarea
              v-model="form.notes"
              label="ملاحظات وتوجيهات خاصة بالطلب (اختياري)"
              variant="outlined"
              density="comfortable"
              rows="2"
              id="field-notes"
            />
          </div>
        </div>

        <!-- Order Summary Sidebar Column (Left) -->
        <div class="checkout-summary-col">
          <div class="jarir-card pa-5 bg-white position-sticky-top">
            <h2 class="text-h6 font-weight-bold mb-4 border-b pb-3 text-navy">ملخص الطلب</h2>

            <!-- Cart Items Brief List -->
            <div class="checkout-items-list max-h-56 overflow-y-auto mb-4 border-b pb-3">
              <div
                v-for="item in cartStore.items"
                :key="item.product.id"
                class="d-flex align-center justify-space-between py-2 gap-2"
              >
                <div class="d-flex align-center gap-2">
                  <img
                    :src="item.product.primary_image || '/assets/placeholder-product.svg'"
                    :alt="item.product.name"
                    class="checkout-item-thumb rounded-xs border"
                  />
                  <div>
                    <div class="checkout-item-title text-caption font-weight-bold text-navy">
                      {{ item.product.name }}
                    </div>
                    <span class="text-caption text-grey">الكمية: {{ item.quantity }}</span>
                  </div>
                </div>
                <span class="text-caption font-weight-bold text-jarir-red">
                  {{ formatPrice(Number(item.product.price) * item.quantity) }}
                </span>
              </div>
            </div>

            <!-- Financials Breakdown -->
            <div class="d-flex justify-space-between mb-2">
              <span class="text-caption text-grey-darken-1">المجموع الفرعي</span>
              <span class="text-caption font-weight-bold text-navy">{{ formatPrice(cartStore.subtotal) }}</span>
            </div>

            <div v-if="cartStore.discountAmount > 0" class="d-flex justify-space-between mb-2 text-success font-weight-bold text-caption">
              <span>خصم الكوبون ({{ cartStore.appliedCoupon?.code }})</span>
              <span>- {{ formatPrice(cartStore.discountAmount) }}</span>
            </div>

            <div class="d-flex justify-space-between mb-2">
              <span class="text-caption text-grey-darken-1">الشحن والتوصيل</span>
              <span class="text-caption font-weight-bold" :class="checkoutStore.deliveryFee === 0 ? 'text-success' : 'text-navy'">
                {{ checkoutStore.deliveryFee === 0 ? 'مجاناً' : formatPrice(checkoutStore.deliveryFee) }}
              </span>
            </div>

            <div class="d-flex justify-space-between mb-3 text-caption text-grey-darken-2 bg-grey-lighten-4 pa-2 rounded-xs">
              <span>ضريبة القيمة المضافة ({{ form.country_code === 'YE' ? '0%' : '15%' }})</span>
              <span>{{ form.country_code === 'YE' ? 'معفاة (0% VAT - تصدير دولي)' : 'مشمولة (ZATCA)' }}</span>
            </div>

            <v-divider class="my-3" />

            <div class="d-flex justify-space-between align-center mb-4">
              <span class="font-weight-bold text-body-1 text-navy">الإجمالي النهائي</span>
              <span class="text-h5 font-weight-black text-jarir-red">
                {{ formatPrice(checkoutStore.estimatedTotal) }}
              </span>
            </div>

            <!-- Installment Notice -->
            <div v-if="form.country_code !== 'YE'" class="installments-preview-box pa-2 bg-grey-lighten-5 border rounded-xs text-caption text-grey-darken-2 mb-4 text-center">
              أو 4 أقساط متساوية بقيمة <strong>{{ formatPrice(Math.round((checkoutStore.estimatedTotal / 4) * 100) / 100) }}</strong> عبر تابي أو تمارا
            </div>
            <div v-else class="installments-preview-box pa-2 bg-grey-lighten-5 border rounded-xs text-caption text-grey-darken-2 mb-4 text-center">
              الدفع متاح لليمن نقداً عند الاستلام (COD) أو عبر التحويل البنكي
            </div>

            <!-- Terms & Conditions Checkbox -->
            <label class="custom-terms-label d-flex align-start gap-2 cursor-pointer mb-4">
              <input type="checkbox" v-model="agreeTerms" class="mt-1" />
              <span class="text-caption text-grey-darken-2">
                أوافق على <router-link to="/customer-care" target="_blank" class="text-navy font-weight-bold">الشروط والأحكام</router-link> وسياسة الخصوصية لمكتبة جرير.
              </span>
            </label>

            <!-- Error Banner -->
            <v-alert v-if="checkoutStore.error" type="error" class="mb-4 jarir-card border-0" closable>
              {{ checkoutStore.error }}
            </v-alert>

            <!-- Submit Button -->
            <v-btn
              type="submit"
              color="#D4070E"
              size="large"
              block
              class="jarir-btn-primary py-3 text-white font-weight-bold text-body-1"
              :loading="checkoutStore.submitting"
              :disabled="!canSubmit"
              id="submit-order-btn"
              elevation="0"
            >
              تأكيد وإتمام الطلب
            </v-btn>
          </div>
        </div>
      </div>
    </v-form>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { accountApi } from '@/api'
import CheckoutCustomerSection from '@/components/checkout/CheckoutCustomerSection.vue'
import CheckoutDeliverySection from '@/components/checkout/CheckoutDeliverySection.vue'
import CheckoutPaymentSection from '@/components/checkout/CheckoutPaymentSection.vue'
import { countryOptions } from '@/data/countries'
import { useCartStore } from '@/stores/cart'
import { useCheckoutStore } from '@/stores/checkout'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'
import { isValidPhoneNumber, normalizePhoneNumber } from '@/utils/phone'

const router = useRouter()
const cartStore = useCartStore()
const checkoutStore = useCheckoutStore()
const catalogStore = useCatalogStore()

const formRef = ref(null)
const zonesLoading = ref(false)
const agreeTerms = ref(true)
const form = checkoutStore.form

const countryZones = computed(() => catalogStore.zones.filter((zone) => zone.country_code === form.country_code))
const paymentMethods = computed(() => {
  const currentCode = (form.country_code || '').toUpperCase()
  return (catalogStore.paymentMethods || []).filter((m) => {
    if (m.blocked_countries && m.blocked_countries.includes(currentCode)) {
      return false
    }
    if (m.allowed_countries && m.allowed_countries.length > 0) {
      return m.allowed_countries.includes(currentCode)
    }
    return true
  })
})
const currency = computed(() => {
  if (form.country_code === 'YE') return 'YER'
  return catalogStore.storeSettings?.currency || 'SAR'
})

// Branches options from store or json
const branchOptions = computed(() => {
  return (catalogStore.branches || []).map((b) => ({
    id: b.id,
    title: `${b.name} (${b.city})`,
    ...b,
  }))
})

const selectedBranchInfo = computed(() => {
  return (catalogStore.branches || []).find((b) => b.id === form.pickup_branch_id) || null
})

const canSubmit = computed(() => {
  if (!agreeTerms.value) return false
  if (form.fulfillment_type === 'delivery') {
    return Boolean(checkoutStore.selectedZone) && !zonesLoading.value
  }
  return Boolean(form.pickup_branch_id)
})

const rules = {
  required: (value) => !!String(value ?? '').trim() || 'هذا الحقل مطلوب',
  requiredPickup: (value) => !!value || 'يرجى اختيار فرع المعرض للاستلام',
  phone: (value) => {
    const isYe = form.country_code === 'YE'
    const msg = isYe
      ? 'أدخل رقم هاتف يمني صحيح مثل ‎+9677XXXXXXXX أو 7XXXXXXXX'
      : 'أدخل رقم الهاتف بصيغته الدولية مع رمز الدولة، مثل ‎+9665XXXXXXXX'
    return isValidPhoneNumber(value, form.country_code) || msg
  },
}

function formatPrice(val) {
  return formatCurrency(val, currency.value)
}

function copyAccountNumber() {
  const number = checkoutStore.selectedPaymentMethod?.account_number
  if (number) navigator.clipboard.writeText(number).catch(() => {})
}

async function loadZones() {
  if (catalogStore.zones.length) return
  zonesLoading.value = true
  try {
    await catalogStore.fetchZones()
  } finally {
    zonesLoading.value = false
  }
}

async function submit() {
  const { valid } = await formRef.value?.validate()
  if (!valid || !canSubmit.value) return

  try {
    form.phone = normalizePhoneNumber(form.phone, form.country_code)
  } catch {
    return
  }

  // If pickup, ensure a dummy zone exists or the first valid zone is passed to satisfy backend FK
  if (form.fulfillment_type === 'pickup' && !form.zone_id && catalogStore.zones.length > 0) {
    form.zone_id = catalogStore.zones[0].id
  }

  const order = await checkoutStore.submitOrder()
  if (order) router.push(`/order-success/${order.number}`)
}

onMounted(async () => {
  const tasks = [
    loadZones(),
    paymentMethods.value.length === 0 ? catalogStore.fetchPaymentMethods() : Promise.resolve(),
    catalogStore.storeSettings ? Promise.resolve() : catalogStore.fetchStoreSettings(),
    catalogStore.branches?.length ? Promise.resolve() : catalogStore.fetchBranches(),
  ]
  if (localStorage.getItem('jarir_auth_token')) {
    tasks.push(accountApi.getProfile().then(({ data }) => {
      if (!form.customer_name) form.customer_name = data.name || ''
      if (!form.phone) form.phone = data.phone || ''
    }).catch(() => {}))
  }
  await Promise.all(tasks)
})
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.checkout-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}

@media (min-width: 960px) {
  .checkout-grid {
    grid-template-columns: 1fr 380px;
  }
}

.step-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  font-weight: 800;
}

.fulfillment-btn {
  background: #ffffff;
  border: 1px solid #d1d5db;
  cursor: pointer;
  transition: all 0.15s ease;
}

.fulfillment-btn:hover {
  border-color: #1A2330;
}

.fulfillment-btn.active {
  border-color: #D4070E;
  background: #fff5f5;
}

.checkout-item-thumb {
  width: 44px;
  height: 44px;
  object-fit: contain;
  background: #ffffff;
}

.checkout-item-title {
  display: -webkit-box;
  -webkit-line-clamp: 1;
  -webkit-box-orient: vertical;
  overflow: hidden;
  max-width: 180px;
}

.position-sticky-top {
  position: sticky;
  top: 80px;
}

.custom-terms-label input {
  accent-color: #D4070E;
  width: 16px;
  height: 16px;
  cursor: pointer;
}
</style>
