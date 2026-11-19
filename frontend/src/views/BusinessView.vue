<template>
  <main class="site-container b2b-page py-6">
    <nav class="breadcrumbs mb-4">
      <router-link to="/">الرئيسية</router-link>
      <v-icon size="15">mdi-chevron-left</v-icon>
      <span>مبيعات الشركات والمدارس (B2B)</span>
    </nav>

    <!-- Hero Section -->
    <section class="b2b-hero bg-navy text-white pa-6 pa-md-10 mb-8 border position-relative overflow-hidden">
      <div class="d-inline-flex align-center gap-2 bg-jarir-red px-3 py-1 text-caption font-weight-bold mb-3">
        <v-icon size="16">mdi-domain</v-icon>
        <span>قسم مبيعات الشركات والجهات التعليمية والحكومية</span>
      </div>
      <h1 class="text-h4 text-md-h3 font-weight-black mb-3">شريكك الموثوق لتجهيز مكاتب العمل والمدارس</h1>
      <p class="text-subtitle-1 text-grey-lighten-2 max-w-750 mb-0">
        نوفر لشركتك ومؤسستك أحدث أجهزة الحواسب، الطابعات، مستلزمات المكاتب، والكتب بأسعار الجملة وفواتير ضريبية معتمدة وفق متطلبات هيئة الزكاة والضريبة (ZATCA).
      </p>
    </section>

    <!-- Key Corporate Benefits -->
    <div class="benefits-grid mb-10">
      <div class="benefit-card">
        <v-icon size="32" color="#0096C7" class="mb-3">mdi-file-certificate-outline</v-icon>
        <h3 class="text-subtitle-1 font-weight-black text-navy mb-1">فواتير ضريبية ZATCA</h3>
        <p class="text-body-2 text-grey-darken-1 mb-0">فواتير إلكترونية متوافقة نظامياً تحوي السجل التجاري ورقمك الضريبي للاسترداد المالي.</p>
      </div>
      <div class="benefit-card">
        <v-icon size="32" color="#0096C7" class="mb-3">mdi-tag-multiple-outline</v-icon>
        <h3 class="text-subtitle-1 font-weight-black text-navy mb-1">أسعار جملة وتخفيضات كميات</h3>
        <p class="text-body-2 text-grey-darken-1 mb-0">عروض أسعار خاصة وتنافسية على الطلبات الكبيرة لمختلف المنتجات والتقنيات.</p>
      </div>
      <div class="benefit-card">
        <v-icon size="32" color="#0096C7" class="mb-3">mdi-credit-card-clock-outline</v-icon>
        <h3 class="text-subtitle-1 font-weight-black text-navy mb-1">تسهيلات دفع وأوامر شراء</h3>
        <p class="text-body-2 text-grey-darken-1 mb-0">قبول أوامر الشراء الرسمية (LPO) للشركات والجهات المؤهلة بعد مراجعة الاعتماد.</p>
      </div>
      <div class="benefit-card">
        <v-icon size="32" color="#0096C7" class="mb-3">mdi-truck-fast-outline</v-icon>
        <h3 class="text-subtitle-1 font-weight-black text-navy mb-1">توريد مباشر لجميع المدن</h3>
        <p class="text-body-2 text-grey-darken-1 mb-0">أسطول توزيع يغطي كافة مناطق المملكة ومتابعة خاصة من مدير حسابات معتمد.</p>
      </div>
    </div>

    <!-- RFQ Submission Form & Status -->
    <div class="rfq-container">
      <div v-if="submittedRfq" class="success-box jarir-card bg-white pa-8 border text-center">
        <v-icon size="64" color="#059669" class="mb-4">mdi-checkbox-marked-circle-outline</v-icon>
        <h2 class="text-h5 font-weight-black text-navy mb-2">تم استلام طلب عرض السعر بنجاح!</h2>
        <p class="text-body-1 text-grey-darken-2 mb-4">
          شكراً لتواصلكم مع قسم الشركات في مكتبة جرير. رقم مرجع طلبكم هو:
        </p>
        <div class="d-inline-block pa-4 bg-grey-lighten-4 border font-mono text-h5 font-weight-black text-jarir-red mb-6" dir="ltr">
          {{ submittedRfq.rfq_number }}
        </div>
        <p class="text-body-2 text-grey-darken-1 max-w-600 mx-auto mb-6">
          سيقوم مدير الحسابات المخصص بالتواصل معكم عبر البريد الإلكتروني والهاتف خلال 24 ساعة عمل مع ملف عرض السعر الرسمي وتفاصيل التوريد.
        </p>
        <div class="d-flex justify-center gap-3">
          <v-btn color="#1A2330" variant="flat" class="text-white rounded-0" @click="resetForm">
            تقديم طلب عرض سعر جديد
          </v-btn>
          <v-btn to="/" variant="outlined" class="rounded-0">
            العودة للرئيسية
          </v-btn>
        </div>
      </div>

      <div v-else class="rfq-form-card jarir-card bg-white pa-6 pa-md-8 border">
        <div class="form-header mb-6 pb-4 border-b">
          <h2 class="text-h5 font-weight-black text-navy mb-2">طلب عرض سعر مخصص (RFQ)</h2>
          <p class="text-body-2 text-grey-darken-1 mb-0">يرجى تعبئة بيانات المنشأة والأصناف المطلوبة ليتسنى لفريقنا إعداد العرض بالكميات والأسعار المعتمدة.</p>
        </div>

        <v-form @submit.prevent="submitQuote">
          <!-- Corporate Details -->
          <h3 class="text-subtitle-1 font-weight-black text-navy mb-3">1. بيانات المنشأة</h3>
          <div class="form-row mb-4">
            <v-text-field
              v-model="form.company_name"
              label="اسم الشركة / المدرسة / الجهة *"
              variant="outlined"
              density="comfortable"
              :rules="[v => !!v || 'اسم المنشأة مطلوب']"
            />
            <v-text-field
              v-model="form.cr_number"
              label="رقم السجل التجاري (CR) *"
              placeholder="1010XXXXXX"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'السجل التجاري مطلوب']"
            />
            <v-text-field
              v-model="form.vat_number"
              label="الرقم الضريبي (15 رقماً) *"
              placeholder="3XXXXXXXXXXXX03"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'الرقم الضريبي مطلوب']"
            />
          </div>

          <!-- Contact Details -->
          <h3 class="text-subtitle-1 font-weight-black text-navy mb-3">2. بيانات مسؤول المشتريات والتواصل</h3>
          <div class="form-row mb-4">
            <v-text-field
              v-model="form.contact_name"
              label="اسم مسؤول التواصل *"
              variant="outlined"
              density="comfortable"
              :rules="[v => !!v || 'اسم المسؤول مطلوب']"
            />
            <v-text-field
              v-model="form.email"
              label="البريد الإلكتروني للعمل *"
              type="email"
              placeholder="purchases@company.com"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'البريد مطلوب']"
            />
            <v-text-field
              v-model="form.phone"
              label="رقم الجوال للتواصل *"
              placeholder="0501234567"
              variant="outlined"
              density="comfortable"
              dir="ltr"
              :rules="[v => !!v || 'رقم الجوال مطلوب']"
            />
            <v-text-field
              v-model="form.city"
              label="المدينة / المقر الرئيسي *"
              placeholder="الرياض، جدة، الدمام..."
              variant="outlined"
              density="comfortable"
              :rules="[v => !!v || 'المدينة مطلوبة']"
            />
          </div>

          <!-- Requested Items -->
          <div class="d-flex justify-space-between align-center mb-3">
            <h3 class="text-subtitle-1 font-weight-black text-navy mb-0">3. المنتجات والكميات المطلوبة</h3>
            <v-btn size="small" variant="outlined" prepend-icon="mdi-plus" @click="addItemRow">
              إضافة صنف آخر
            </v-btn>
          </div>

          <div class="items-table mb-6">
            <div
              v-for="(item, idx) in form.requested_items"
              :key="idx"
              class="item-row d-flex flex-column flex-sm-row gap-2 align-center pa-3 bg-grey-lighten-5 border mb-2"
            >
              <div class="flex-grow-1 w-100">
                <v-text-field
                  v-model="item.name"
                  label="اسم المنتج أو الموديل (مثل: أجهزة لابتوب HP أو ورق A4)"
                  variant="outlined"
                  density="compact"
                  hide-details
                />
              </div>
              <div style="max-width: 130px;" class="w-100">
                <v-text-field
                  v-model.number="item.quantity"
                  label="الكمية"
                  type="number"
                  min="1"
                  variant="outlined"
                  density="compact"
                  hide-details
                  dir="ltr"
                />
              </div>
              <div class="flex-grow-1 w-100">
                <v-text-field
                  v-model="item.specs"
                  label="مواصفات أو ملاحظات إضافية"
                  variant="outlined"
                  density="compact"
                  hide-details
                />
              </div>
              <v-btn
                v-if="form.requested_items.length > 1"
                icon="mdi-delete-outline"
                variant="text"
                color="error"
                size="small"
                @click="removeItemRow(idx)"
              />
            </div>
          </div>

          <v-alert v-if="error" type="error" variant="tonal" class="mb-4" closable>{{ error }}</v-alert>

          <v-btn
            type="submit"
            color="#D4070E"
            size="large"
            block
            class="text-white font-weight-black rounded-0"
            :loading="submitting"
          >
            إرسال طلب عرض السعر
          </v-btn>
        </v-form>
      </div>
    </div>
  </main>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { b2bApi } from '@/api'

const form = reactive({
  company_name: '',
  cr_number: '',
  vat_number: '',
  contact_name: '',
  email: '',
  phone: '',
  city: 'الرياض',
  project_title: 'طلب تجهيز مستلزمات وتقنية',
  requested_items: [
    { name: '', quantity: 10, specs: '' },
  ],
})

const submitting = ref(false)
const submittedRfq = ref(null)
const error = ref('')

function addItemRow() {
  form.requested_items.push({ name: '', quantity: 5, specs: '' })
}

function removeItemRow(index) {
  form.requested_items.splice(index, 1)
}

function resetForm() {
  submittedRfq.value = null
  form.company_name = ''
  form.cr_number = ''
  form.vat_number = ''
  form.contact_name = ''
  form.email = ''
  form.phone = ''
  form.requested_items = [{ name: '', quantity: 10, specs: '' }]
}

async function submitQuote() {
  if (!form.company_name || !form.cr_number || !form.contact_name || !form.phone) {
    error.value = 'يرجى إكمال جميع الحقول المطلوبة'
    return
  }
  submitting.value = true
  error.value = ''
  try {
    const res = await b2bApi.submitRFQ(form)
    submittedRfq.value = res.data
  } catch (err) {
    console.error('Failed to submit B2B RFQ', err)
    error.value = err.response?.data?.detail || 'حدث خطأ أثناء إرسال الطلب. يرجى التأكد من البيانات والمحاولة مجدداً.'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.b2b-page {
  max-width: 1200px;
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
.max-w-750 {
  max-width: 750px;
}
.max-w-600 {
  max-width: 600px;
}
.benefits-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}
.benefit-card {
  background: #ffffff;
  padding: 24px 20px;
  border: 1px solid #e2e8f0;
}
.form-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}
</style>
