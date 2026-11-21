<template>
  <main class="site-container account-page">
    <nav class="breadcrumbs">
      <router-link to="/">الرئيسية</router-link>
      <v-icon size="15">mdi-chevron-left</v-icon>
      <span>حسابي</span>
    </nav>

    <section v-if="!authenticated" class="sign-in-layout">
      <div class="sign-in-intro">
        <span class="account-avatar"><v-icon size="34">mdi-account-outline</v-icon></span>
        <div>
          <p>مرحباً بك في متجر مِداد</p>
          <h1>سجّل الدخول إلى حسابك</h1>
          <span>أدخل رقم جوالك وسنرسل لك رمز تحقق لمرة واحدة.</span>
        </div>
      </div>

      <v-card class="sign-in-card" rounded="0" variant="outlined">
        <v-form @submit.prevent="codeSent ? verifyCode() : requestCode()">
          <v-text-field
            v-model="phone"
            label="رقم الهاتف بصيغته الدولية"
            placeholder="+12025550123"
            hint="أضف رمز الدولة، مثل ‎+966 أو ‎+1. يقبل رقم السعودية المحلي أيضاً."
            persistent-hint
            type="tel"
            autocomplete="tel"
            dir="ltr"
            variant="outlined"
            :disabled="codeSent || busy"
            :rules="[phoneRule]"
          />
          <v-text-field
            v-if="codeSent"
            v-model="code"
            label="رمز التحقق"
            placeholder="000000"
            inputmode="numeric"
            autocomplete="one-time-code"
            dir="ltr"
            variant="outlined"
            maxlength="6"
            :rules="[codeRule]"
          />
          <v-alert v-if="error" type="error" variant="tonal" class="mb-4">{{ error }}</v-alert>
          <v-alert v-if="debugCode" type="info" variant="tonal" class="mb-4">
            رمز الاختبار المحلي: <strong dir="ltr">{{ debugCode }}</strong>
          </v-alert>
          <v-btn type="submit" color="primary" size="large" block :loading="busy">
            {{ codeSent ? 'تأكيد الرمز والدخول' : 'إرسال رمز التحقق' }}
          </v-btn>
          <v-btn v-if="codeSent" variant="text" block class="mt-2" :disabled="busy" @click="resetCode">
            تغيير رقم الجوال
          </v-btn>
        </v-form>
      </v-card>
      <p class="guest-checkout-note">يمكنك إتمام الشراء كضيف دون تسجيل الدخول.</p>
    </section>

    <template v-else>
      <section class="account-welcome">
        <span class="account-avatar"><v-icon size="34">mdi-account-outline</v-icon></span>
        <div class="welcome-copy">
          <p>أهلاً بك</p>
          <h1>{{ customer.name || 'حساب مِداد' }}</h1>
          <span dir="ltr">{{ customer.phone }}</span>
        </div>
        <v-btn class="logout-button" variant="outlined" prepend-icon="mdi-logout" @click="logout">تسجيل الخروج</v-btn>
      </section>

      <section class="account-profile">
        <div>
          <h2>بيانات الحساب</h2>
          <p>استخدم رقم الجوال نفسه الذي أدخلته عند طلباتك السابقة.</p>
        </div>
        <v-form class="profile-form" @submit.prevent="saveProfile">
          <v-text-field v-model="profileName" label="الاسم الكامل" variant="outlined" density="compact" hide-details />
          <v-btn color="primary" type="submit" :loading="savingProfile">حفظ الاسم</v-btn>
        </v-form>
      </section>

      <div class="account-grid">
        <router-link to="/wishlist" class="account-card">
          <v-icon>mdi-heart-outline</v-icon><strong>قائمة الرغبات</strong>
          <span>{{ wishlist.count }} منتجات محفوظة على هذا الجهاز</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </router-link>
        <div class="account-card cursor-pointer" @click="activeSubSection = 'jdc'">
          <v-icon color="#0096C7">mdi-card-account-details-outline</v-icon><strong>بطاقة خصم مِداد (Midad Card)</strong>
          <span>خصم 10% فوري على الكتب والأدوات المكتبية</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </div>
        <div class="account-card cursor-pointer" @click="activeSubSection = 'digital'">
          <v-icon color="#059669">mdi-shield-key-outline</v-icon><strong>خزنة البطاقات الرقمية</strong>
          <span>كشف أكواد بطاقات الألعاب والاشتراكات الرقمية</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </div>
        <div class="account-card cursor-pointer" @click="activeSubSection = 'returns'">
          <v-icon color="#0096C7">mdi-keyboard-return</v-icon><strong>إدارة المرتجعات (RMA)</strong>
          <span>طلب استرجاع أو استبدال أو متابعة حالة الإرجاع</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </div>
        <router-link to="/trade-in" class="account-card">
          <v-icon color="#1A2330">mdi-swap-horizontal-bold</v-icon><strong>خدمة الاستبدال (Trade-In)</strong>
          <span>استبدل جهازك القديم بجديد فوراً بأفضل قيمة</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </router-link>
        <router-link to="/warranty-repair" class="account-card">
          <v-icon color="#0096C7">mdi-wrench-clock</v-icon><strong>الضمان والصيانة (مِداد كير)</strong>
          <span>فحص سريان الضمان وفتح ومتابعة تذاكر الصيانة</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </router-link>
        <div class="account-card cursor-pointer" @click="activeSubSection = 'pdpl'">
          <v-icon color="#4F46E5">mdi-shield-account-outline</v-icon><strong>الخصوصية وبياناتي</strong>
          <span>تصدير البيانات وحذف الحساب</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </div>
        <router-link to="/customer-care" class="account-card">
          <v-icon>mdi-help-circle-outline</v-icon><strong>خدمة العملاء والمساعدة</strong>
          <span>الأسئلة الشائعة وسياسات المتجر والتواصل</span>
          <v-icon class="card-arrow">mdi-chevron-left</v-icon>
        </router-link>
      </div>

      <!-- JDC Card Modal / Panel -->
      <section v-if="activeSubSection === 'jdc'" class="jdc-section jarir-card pa-6 bg-white my-6 border">
        <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <div class="d-flex align-center gap-2">
            <v-icon size="24" color="#0096C7">mdi-card-bulleted</v-icon>
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">بطاقة خصم مِداد الرقمية (MIDAD Card)</h2>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="activeSubSection = ''" />
        </div>
        <div class="jdc-card-visual pa-5 rounded-xs text-white bg-navy position-relative overflow-hidden mb-4" style="background: linear-gradient(135deg, #0D2240 0%, #15365E 100%);">
          <div class="d-flex justify-space-between align-center mb-6">
            <span class="text-h6 font-weight-black">مِداد</span>
            <span class="discount-pill bg-jarir-red px-2 py-1 text-caption font-weight-bold rounded-xs" style="background-color: #0096C7 !important;">خصم 10%</span>
          </div>
          <div class="text-caption text-grey-lighten-2 mb-1">رقم بطاقة الخصم</div>
          <div class="jdc-number font-mono text-h5 font-weight-black letter-spacing-2 mb-4">
            MDC-{{ (customer.phone || '966500000000').slice(-8) }}
          </div>
          <div class="d-flex justify-space-between align-end">
            <span class="text-caption text-grey-lighten-1">{{ customer.name || 'حامل البطاقة المعتمد' }}</span>
            <v-icon size="36">mdi-barcode</v-icon>
          </div>
        </div>
        <p class="text-caption text-grey-darken-1 mb-0">
          تمنحك بطاقة خصم مِداد خصماً فورياً 10% على جميع الكتب العربية والإنجليزية والأدوات المكتبية والمدرسية عبر الموقع.
        </p>
      </section>

      <!-- Digital Vault Section -->
      <section v-if="activeSubSection === 'digital'" class="digital-vault-section jarir-card pa-6 bg-white my-6 border">
        <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <div class="d-flex align-center gap-2">
            <v-icon size="24" color="#059669">mdi-cellphone-key</v-icon>
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">خزنة الأكواد والبطاقات الرقمية</h2>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="activeSubSection = ''" />
        </div>
        <p class="text-body-2 text-grey-darken-1 mb-4">
          أدخل رقم الطلب ومعرف البند لكشف الرمز الرقمي المشفر لبطاقات بلايستيشن، أبل، شاهد، أو الأكواد الرقمية.
        </p>
        <div class="d-flex flex-column flex-sm-row gap-2 mb-4">
          <v-text-field
            v-model="vaultOrderNumber"
            label="رقم الطلب (JR-XXXXXX)"
            density="compact"
            variant="outlined"
            hide-details
            dir="ltr"
          />
          <v-text-field
            v-model="vaultItemId"
            label="معرف البند (Item ID)"
            density="compact"
            variant="outlined"
            type="number"
            hide-details
            dir="ltr"
          />
          <v-btn
            color="#059669"
            class="text-white font-weight-bold"
            :loading="revealingCode"
            @click="handleRevealCode"
          >
            كشف الرمز
          </v-btn>
        </div>

        <div v-if="revealedCode" class="revealed-code-box pa-4 bg-green-lighten-5 border rounded-xs d-flex justify-space-between align-center">
          <div>
            <div class="text-caption text-grey-darken-2">الرمز الرقمي السري:</div>
            <strong class="text-h6 font-mono font-weight-black text-navy letter-spacing-1">{{ revealedCode }}</strong>
          </div>
          <v-btn
            size="small"
            color="#059669"
            variant="flat"
            prepend-icon="mdi-content-copy"
            class="font-weight-bold text-white"
            @click="copyRevealedCode"
          >
            {{ codeCopied ? 'تم النسخ!' : 'نسخ الرمز' }}
          </v-btn>
        </div>
        <v-alert v-if="vaultError" type="error" variant="tonal" class="mt-3" closable>{{ vaultError }}</v-alert>
      </section>

      <!-- Returns & RMA Section -->
      <section v-if="activeSubSection === 'returns'" class="returns-section jarir-card pa-6 bg-white my-6 border">
        <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <div class="d-flex align-center gap-2">
            <v-icon size="24" color="#D4070E">mdi-keyboard-return</v-icon>
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">إدارة طلبات الإرجاع والاستبدال (RMA)</h2>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="activeSubSection = ''" />
        </div>
        <p class="text-body-2 text-grey-darken-1 mb-4">
          يمكنك الاستعلام عن طلب إرجاع قائم باستخدام رقم طلب الإرجاع (RMA)، أو بدء طلب استرجاع لطلب مستلم سابق.
        </p>
        <div class="d-flex flex-column flex-sm-row gap-2 mb-4">
          <v-text-field
            v-model="rmaNumberInput"
            label="رقم طلب الإرجاع (مثل: RMA-123456)"
            density="compact"
            variant="outlined"
            hide-details
            dir="ltr"
          />
          <v-btn
            color="#D4070E"
            class="text-white font-weight-bold"
            :loading="rmaLoading"
            @click="handleTrackRMA"
          >
            استعلام
          </v-btn>
        </div>
        <v-alert v-if="rmaError" type="error" variant="tonal" class="mb-4" closable>{{ rmaError }}</v-alert>
        <div v-if="rmaData" class="pa-4 bg-grey-lighten-5 border mb-4 text-body-2">
          <div class="d-flex justify-space-between py-1 border-b">
            <span>رقم الإرجاع:</span>
            <strong class="font-mono text-navy" dir="ltr">{{ rmaData.number }}</strong>
          </div>
          <div class="d-flex justify-space-between py-1 border-b">
            <span>الحالة:</span>
            <v-chip size="small" color="primary" variant="flat">{{ rmaData.status_display }}</v-chip>
          </div>
          <div class="d-flex justify-space-between py-1 border-b">
            <span>سبب الإرجاع:</span>
            <span>{{ rmaData.reason_display }}</span>
          </div>
          <div class="d-flex justify-space-between py-1 border-b">
            <span>طريقة الاسترداد:</span>
            <span>{{ rmaData.refund_method_display }}</span>
          </div>
          <div v-if="rmaData.credit_note_number" class="d-flex justify-space-between py-1">
            <span>رقم الإشعار الدائن ZATCA:</span>
            <strong class="font-mono text-jarir-red" dir="ltr">{{ rmaData.credit_note_number }}</strong>
          </div>
        </div>
      </section>

      <!-- PDPL Privacy Section -->
      <section v-if="activeSubSection === 'pdpl'" class="pdpl-section jarir-card pa-6 bg-white my-6 border">
        <div class="d-flex justify-space-between align-center mb-4 pb-2 border-b">
          <div class="d-flex align-center gap-2">
            <v-icon size="24" color="#4F46E5">mdi-shield-account</v-icon>
            <h2 class="text-subtitle-1 font-weight-black text-navy mb-0">حماية البيانات والخصوصية</h2>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="activeSubSection = ''" />
        </div>
        <p class="text-body-2 text-grey-darken-1 mb-4">
          يحق لك الاطلاع على بياناتك الشخصية وحفظ نسخة منها أو طلب محوها نهائياً.
        </p>

        <div class="d-flex flex-column flex-sm-row gap-4 mb-4">
          <v-btn
            color="#1A2330"
            variant="flat"
            prepend-icon="mdi-download"
            class="text-white font-weight-bold"
            :loading="exportingData"
            @click="handleExportData"
          >
            تصدير نسختي من البيانات (JSON)
          </v-btn>
          <v-btn
            color="error"
            variant="outlined"
            prepend-icon="mdi-account-remove"
            class="font-weight-bold"
            :loading="erasingAccount"
            @click="handleErasure"
          >
            طلب محو البيانات وإغلاق الحساب
          </v-btn>
        </div>

        <v-alert v-if="pdplSuccess" type="success" variant="tonal" class="mb-3" closable>{{ pdplSuccess }}</v-alert>
        <v-alert v-if="pdplError" type="error" variant="tonal" class="mb-3" closable>{{ pdplError }}</v-alert>
      </section>

      <section class="orders-section">
        <div class="orders-heading">
          <div><h2>طلباتي</h2><p>الطلبات المرتبطة برقم جوالك</p></div>
          <v-btn variant="text" prepend-icon="mdi-refresh" :loading="loadingOrders" @click="loadOrders">تحديث</v-btn>
        </div>
        <v-alert v-if="error" type="error" variant="tonal" class="mb-4">{{ error }}</v-alert>
        <div v-if="loadingOrders" class="orders-loading"><v-progress-circular indeterminate color="primary" /></div>
        <div v-else-if="orders.length" class="orders-list">
          <article v-for="order in orders" :key="order.number" class="order-card">
            <div class="order-main">
              <div><span class="order-caption">رقم الطلب</span><strong dir="ltr">{{ order.number }}</strong></div>
              <v-chip size="small" color="primary" variant="tonal">{{ order.status_display }}</v-chip>
            </div>
            <div class="order-details">
              <span>{{ formatDate(order.created_at) }}</span>
              <span>{{ order.items.length }} منتجات</span>
              <strong>{{ formatPrice(order.total, order.currency_code) }}</strong>
            </div>
            <router-link :to="{ path: '/track', query: { number: order.number } }">تفاصيل التتبع <v-icon size="16">mdi-arrow-left</v-icon></router-link>
          </article>
        </div>
        <v-empty-state v-else icon="mdi-package-variant-closed" title="لا توجد طلبات بعد" text="ستظهر طلباتك هنا بعد إتمام الشراء بهذا الرقم." />
      </section>
    </template>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { accountApi, digitalApi, privacyApi, returnsApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'
import { useWishlistStore } from '@/stores/wishlist'
import { formatCurrency } from '@/utils/currency'
import { isValidPhoneNumber, normalizePhoneNumber, westernDigits } from '@/utils/phone'

const wishlist = useWishlistStore()
const catalogStore = useCatalogStore()
const phone = ref('')
const code = ref('')
const debugCode = ref('')
const codeSent = ref(false)
const authenticated = ref(false)
const busy = ref(false)
const loadingOrders = ref(false)
const savingProfile = ref(false)
const error = ref('')
const customer = ref({ phone: '', name: '' })
const profileName = ref('')
const orders = ref([])

const activeSubSection = ref('')
const vaultOrderNumber = ref('')
const vaultItemId = ref('')
const revealingCode = ref(false)
const revealedCode = ref('')
const codeCopied = ref(false)
const vaultError = ref('')

async function handleRevealCode() {
  if (!vaultOrderNumber.value.trim() || !vaultItemId.value) return
  revealingCode.value = true
  vaultError.value = ''
  revealedCode.value = ''
  codeCopied.value = false
  try {
    const res = await digitalApi.revealCode({
      order_number: vaultOrderNumber.value.trim(),
      item_id: Number(vaultItemId.value),
      phone: customer.value.phone,
    })
    revealedCode.value = res.data.code
  } catch (err) {
    vaultError.value = err.userMessage || 'تعذر كشف الرمز. تحقق من رقم الطلب ورقم الهاتف.'
  } finally {
    revealingCode.value = false
  }
}

function copyRevealedCode() {
  if (!revealedCode.value) return
  navigator.clipboard.writeText(revealedCode.value).then(() => {
    codeCopied.value = true
    setTimeout(() => { codeCopied.value = false }, 2000)
  }).catch(() => {})
}

// RMA & Returns
const rmaNumberInput = ref('')
const rmaLoading = ref(false)
const rmaData = ref(null)
const rmaError = ref('')

async function handleTrackRMA() {
  if (!rmaNumberInput.value.trim()) return
  rmaLoading.value = true
  rmaError.value = ''
  rmaData.value = null
  try {
    const res = await returnsApi.getReturn(rmaNumberInput.value.trim())
    rmaData.value = res.data
  } catch (err) {
    rmaError.value = err.response?.data?.detail || 'تعذر العثور على طلب الإرجاع. يرجى التأكد من الرقم.'
  } finally {
    rmaLoading.value = false
  }
}

// PDPL Privacy
const exportingData = ref(false)
const erasingAccount = ref(false)
const pdplSuccess = ref('')
const pdplError = ref('')

async function handleExportData() {
  exportingData.value = true
  pdplSuccess.value = ''
  pdplError.value = ''
  try {
    const res = await privacyApi.exportData()
    const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `jarir_customer_data_${Date.now()}.json`
    a.click()
    URL.revokeObjectURL(url)
    pdplSuccess.value = 'تم تصدير وتحميل ملف بياناتك الشخصية بنجاح.'
  } catch (err) {
    pdplError.value = err.response?.data?.detail || 'تعذر تصدير البيانات. يرجى المحاولة لاحقاً.'
  } finally {
    exportingData.value = false
  }
}

async function handleErasure() {
  if (!confirm('هل أنت متأكد من رغبتك في محو كافة بياناتك وحذف حسابك نهائياً وفق نظام PDPL؟')) return
  erasingAccount.value = true
  pdplSuccess.value = ''
  pdplError.value = ''
  try {
    const res = await privacyApi.requestErasure()
    pdplSuccess.value = res.data?.detail || 'تم تقديم طلب محو البيانات بنجاح، سيتم تسجيل خروجك الآن.'
    setTimeout(() => {
      logout()
    }, 2500)
  } catch (err) {
    pdplError.value = err.response?.data?.detail || 'تعذر تقديم طلب محو البيانات.'
  } finally {
    erasingAccount.value = false
  }
}

const countryCode = computed(() => catalogStore.storeSettings?.operating_country === 'YE' ? 'YE' : (localStorage.getItem('jarir_country') || 'SA'))
const phoneRule = (value) => isValidPhoneNumber(value, countryCode.value) || (countryCode.value === 'YE' ? 'أدخل رقم الهاتف مع رمز الدولة، مثل ‎+9677XXXXXXXX' : 'أدخل رقم الهاتف مع رمز الدولة، مثل ‎+9665XXXXXXXX')
const codeRule = (value) => /^\d{6}$/.test(westernDigits(value)) || 'أدخل رمزاً من 6 أرقام'

function getErrorMessage(caught) {
  return caught?.response?.data?.detail || caught?.userMessage || 'تعذّر إكمال الطلب. حاول مرة أخرى.'
}

async function requestCode() {
  error.value = ''
  busy.value = true
  try {
    phone.value = normalizePhoneNumber(phone.value, countryCode.value)
    const { data } = await accountApi.requestPhoneCode(phone.value)
    codeSent.value = true
    debugCode.value = data.debug_code || ''
  } catch (caught) {
    error.value = getErrorMessage(caught)
  } finally {
    busy.value = false
  }
}

async function verifyCode() {
  error.value = ''
  busy.value = true
  try {
    phone.value = normalizePhoneNumber(phone.value, countryCode.value)
    const { data } = await accountApi.verifyPhoneCode(phone.value, westernDigits(code.value))
    localStorage.setItem('jarir_auth_token', data.token)
    customer.value = { phone: data.phone, name: data.name || '' }
    profileName.value = data.name || ''
    authenticated.value = true
    await Promise.all([loadProfile(), loadOrders()])
  } catch (caught) {
    error.value = getErrorMessage(caught)
  } finally {
    busy.value = false
  }
}

function resetCode() {
  codeSent.value = false
  code.value = ''
  debugCode.value = ''
  error.value = ''
}

async function loadProfile() {
  const { data } = await accountApi.getProfile()
  customer.value = data
  profileName.value = data.name || ''
}

async function loadOrders() {
  loadingOrders.value = true
  try {
    const { data } = await accountApi.getOrders()
    orders.value = data
    error.value = ''
  } catch (caught) {
    error.value = getErrorMessage(caught)
  } finally {
    loadingOrders.value = false
  }
}

async function saveProfile() {
  savingProfile.value = true
  error.value = ''
  try {
    const { data } = await accountApi.updateProfile(profileName.value)
    customer.value = data
  } catch (caught) {
    error.value = getErrorMessage(caught)
  } finally {
    savingProfile.value = false
  }
}

async function logout() {
  try { await accountApi.logout() } catch { /* Clear the local session even if the token expired. */ }
  localStorage.removeItem('jarir_auth_token')
  authenticated.value = false
  customer.value = { phone: '', name: '' }
  orders.value = []
  resetCode()
}

function formatPrice(value, code = catalogStore.storeSettings?.currency) {
  return formatCurrency(value, code)
}

function formatDate(value) {
  return new Intl.DateTimeFormat('ar-SA', { dateStyle: 'medium' }).format(new Date(value))
}

onMounted(async () => {
  const settingsTask = catalogStore.storeSettings ? Promise.resolve() : catalogStore.fetchStoreSettings()
  if (!localStorage.getItem('jarir_auth_token')) {
    await settingsTask
    return
  }
  authenticated.value = true
  try {
    await Promise.all([loadProfile(), loadOrders(), settingsTask])
  } catch {
    localStorage.removeItem('jarir_auth_token')
    authenticated.value = false
  }
})
</script>

<style scoped>
.account-page { min-height: 65vh; padding-top: 20px; padding-bottom: 38px; }
.breadcrumbs { display: flex; align-items: center; gap: 7px; margin-bottom: 20px; color: #788397; font-size: 13px; }
.breadcrumbs a { color: #374151; text-decoration: none; }
.sign-in-layout { max-width: 590px; margin: 28px auto 50px; }
.sign-in-intro, .account-welcome { display: flex; align-items: center; gap: 17px; padding: 24px; border: 1px solid #e4e7ec; background: #fafafa; }
.account-avatar { flex: 0 0 auto; width: 62px; height: 62px; display: grid; place-items: center; border-radius: 50%; color: var(--jarir-red); background: #fff; }
.sign-in-intro p, .sign-in-intro h1, .account-welcome p, .account-welcome h1 { margin: 0 0 5px; }
.sign-in-intro p, .account-welcome p { color: #6b7280; font-size: 13px; }
.sign-in-intro h1, .account-welcome h1 { font-size: 22px; }
.sign-in-intro span, .account-welcome span { color: #6b7280; font-size: 13px; }
.sign-in-card { margin-top: 14px; padding: 24px; }
.guest-checkout-note { margin: 12px 0; text-align: center; color: #6b7280; font-size: 13px; }
.account-welcome { margin-bottom: 18px; }
.welcome-copy { flex: 1; }
.logout-button { flex: 0 0 auto; }
.account-profile { display: flex; align-items: center; justify-content: space-between; gap: 20px; padding: 18px 20px; border: 1px solid #e4e7ec; }
.account-profile h2, .orders-heading h2 { margin: 0 0 5px; font-size: 17px; }
.account-profile p, .orders-heading p { margin: 0; color: #6b7280; font-size: 13px; }
.profile-form { display: flex; align-items: center; gap: 10px; width: min(480px, 60%); }
.profile-form .v-input { flex: 1; }
.account-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin: 16px 0 24px; }
.account-card { position: relative; min-height: 120px; display: flex; flex-direction: column; align-items: flex-start; gap: 8px; padding: 18px; border: 1px solid #e4e7ec; color: #293444; text-decoration: none; }
.account-card > .v-icon:first-child { color: var(--jarir-red); font-size: 25px; }
.account-card strong { font-size: 16px; }
.account-card span { color: #6b7280; font-size: 13px; }
.account-card:hover { border-color: var(--jarir-red); }
.account-card .card-arrow { position: absolute; top: 18px; inset-inline-end: 16px; color: #788397; }
.orders-section { border: 1px solid #e4e7ec; padding: 20px; }
.orders-heading { display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; }
.orders-loading { min-height: 130px; display: grid; place-items: center; }
.orders-list { display: grid; gap: 10px; }
.order-card { padding: 16px; border: 1px solid #edf0f3; }
.order-main, .order-details { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.order-caption { display: block; margin-bottom: 4px; color: #778196; font-size: 12px; }
.order-details { flex-wrap: wrap; margin: 12px 0; color: #6b7280; font-size: 13px; }
.order-details strong { color: #293444; }
.order-card > a { display: inline-flex; align-items: center; gap: 6px; color: var(--jarir-red); font-size: 13px; text-decoration: none; }
@media (max-width: 650px) {
  .sign-in-intro, .account-welcome { align-items: flex-start; padding: 17px; }
  .sign-in-intro h1, .account-welcome h1 { font-size: 19px; }
  .account-welcome { flex-wrap: wrap; }
  .logout-button { margin-inline-start: auto; }
  .account-profile { align-items: stretch; flex-direction: column; }
  .profile-form { width: 100%; }
  .account-grid { grid-template-columns: 1fr; }
  .orders-section { padding: 15px; }
}
</style>
