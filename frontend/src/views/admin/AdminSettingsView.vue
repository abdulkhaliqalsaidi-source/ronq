<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-6">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">إعدادات المتجر والهوية</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          تخصيص اسم المتجر، الشعار، الألوان، العملة، وخيارات التشغيل الديناميكية
        </p>
      </div>

      <v-btn
        color="#0D2240"
        class="text-white font-weight-bold"
        prepend-icon="mdi-content-save-outline"
        :loading="saving"
        @click="saveSettings"
      >
        حفظ الإعدادات
      </v-btn>
    </div>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>
    <v-alert v-if="successMessage" type="success" variant="tonal" class="mb-4">{{ successMessage }}</v-alert>

    <v-row v-if="loading">
      <v-col cols="12" md="6"><v-skeleton-loader type="article" /></v-col>
      <v-col cols="12" md="6"><v-skeleton-loader type="article" /></v-col>
    </v-row>

    <v-row v-else>
      <!-- Branding & Colors -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border h-100">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-4">الهوية البصرية والشعار</h2>

          <v-text-field
            v-model="form.store_name"
            label="اسم المتجر"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />

          <v-text-field
            v-model="form.tagline"
            label="الشعار النصي للمتجر (Tagline)"
            variant="outlined"
            density="comfortable"
            placeholder="منبع المعرفة والتقنية"
            class="mb-4"
          />

          <div class="mb-4">
            <div class="text-caption font-weight-bold text-grey-darken-1 mb-2">شعار المتجر (Logo)</div>
            <div class="d-flex align-center ga-4 mb-2">
              <v-avatar size="56" rounded="lg" class="border bg-grey-lighten-4">
                <v-img v-if="logoPreview" :src="logoPreview" contain />
                <v-icon v-else color="grey">mdi-image-outline</v-icon>
              </v-avatar>
              <v-file-input
                v-model="logoFile"
                label="اختر صورة شعار جديدة"
                accept="image/*"
                variant="outlined"
                density="compact"
                prepend-icon=""
                prepend-inner-icon="mdi-upload"
                hide-details
                @update:model-value="onLogoSelected"
              />
            </div>
          </div>

          <div class="mb-4">
            <div class="text-caption font-weight-bold text-grey-darken-1 mb-2">أيقونة المتصفح (Favicon)</div>
            <div class="d-flex align-center ga-4 mb-2">
              <v-avatar size="40" rounded="md" class="border bg-grey-lighten-4">
                <v-img v-if="faviconPreview" :src="faviconPreview" contain />
                <v-icon v-else size="20" color="grey">mdi-star-circle-outline</v-icon>
              </v-avatar>
              <v-file-input
                v-model="faviconFile"
                label="اختر أيقونة الموقع"
                accept="image/*"
                variant="outlined"
                density="compact"
                prepend-icon=""
                prepend-inner-icon="mdi-upload"
                hide-details
                @update:model-value="onFaviconSelected"
              />
            </div>
          </div>

          <!-- Live Brand Preview -->
          <div class="pa-3 rounded-lg border bg-grey-lighten-5 mt-2">
            <div class="text-caption font-weight-bold text-grey-darken-1 mb-2">معاينة الهوية في الهيدر</div>
            <div class="d-flex align-center ga-2">
              <img :src="logoPreview || '/assets/midad/logo-mark.svg'" alt="معاينة الشعار" height="34" style="max-width: 110px; object-fit: contain;" />
              <div>
                <div class="font-weight-black text-body-2 text-navy">{{ form.store_name || 'مِداد' }}</div>
                <div class="text-caption font-weight-bold" style="color: #0096C7;">{{ form.tagline || 'منبع المعرفة والتقنية' }}</div>
              </div>
            </div>
          </div>
        </v-card>
      </v-col>

      <!-- Financials & Operations -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border h-100">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-4">الإعدادات المالية والتشغيلية</h2>

          <v-row>
            <v-col cols="12" sm="6">
              <v-select
                v-model="form.currency"
                :items="currencyOptions"
                label="العملة الافتراضية"
                variant="outlined"
                density="comfortable"
              />
            </v-col>
            <v-col cols="12" sm="6">
              <v-text-field
                v-model="form.usd_rate"
                label="سعر صرف الدولار (اختياري)"
                type="number"
                step="0.01"
                variant="outlined"
                density="comfortable"
              />
            </v-col>
          </v-row>

          <v-text-field
            v-model="form.whatsapp_number"
            label="رقم واتساب للتواصل"
            placeholder="+966500000000"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />

          <v-select
            v-model="form.operating_country"
            :items="operatingCountryOptions"
            label="نطاق التشغيل الجغرافي"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />

          <v-text-field
            v-model="form.tax_note"
            label="ملاحظة الضريبة أسفل سعر المنتج (اختياري)"
            placeholder="مثال: شامل ضريبة القيمة المضافة 15% أو الأسعار بالريال اليمني"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />

          <div class="d-flex flex-column ga-1 mb-3">
            <v-switch
              v-model="form.enable_delivery"
              label="تفعيل خدمة التوصيل للمنازل"
              color="#0096C7"
              hide-details
            />
            <v-switch
              v-model="form.enable_wallet_payment"
              label="تفعيل الدفع عبر المحافظ الإلكترونية"
              color="#0096C7"
              hide-details
            />
          </div>

          <v-textarea
            v-model="form.return_policy"
            label="ملخص سياسة الاسترجاع"
            rows="2"
            variant="outlined"
            density="comfortable"
            class="mb-3"
          />

          <v-textarea
            v-model="form.footer_description"
            label="وصف المتجر في الفوتر (اختياري)"
            rows="2"
            variant="outlined"
            density="comfortable"
          />
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useAdminDashboardStore } from '@/stores/adminDashboard'

const dashboardStore = useAdminDashboardStore()
const { loading, savingSettings: saving, error: errorMessage } = storeToRefs(dashboardStore)

const successMessage = ref('')
const logoFile = ref(null)
const logoPreview = ref('')
const faviconFile = ref(null)
const faviconPreview = ref('')

const currencyOptions = ['SAR', 'YER', 'AED', 'KWD', 'QAR', 'BHD', 'OMR', 'USD']
const operatingCountryOptions = [
  { title: 'جميع الدول (متعدد)', value: 'ALL' },
  { title: 'اليمن فقط (YE)', value: 'YE' },
  { title: 'السعودية فقط (SA)', value: 'SA' },
]

const form = ref({
  store_name: 'مِداد',
  tagline: 'منبع المعرفة والتقنية',
  whatsapp_number: '',
  currency: 'SAR',
  usd_rate: '',
  operating_country: 'ALL',
  tax_note: '',
  footer_description: '',
  return_policy: '',
  enable_delivery: true,
  enable_wallet_payment: true,
})

function onLogoSelected(files) {
  const file = Array.isArray(files) ? files[0] : files
  if (file instanceof File) {
    logoPreview.value = URL.createObjectURL(file)
  }
}

function onFaviconSelected(files) {
  const file = Array.isArray(files) ? files[0] : files
  if (file instanceof File) {
    faviconPreview.value = URL.createObjectURL(file)
  }
}

async function loadSettings() {
  const data = await dashboardStore.fetchSettings()
  form.value = {
    store_name: data.store_name || 'مِداد',
    tagline: data.tagline || 'منبع المعرفة والتقنية',
    whatsapp_number: data.whatsapp_number || '',
    currency: data.currency || 'SAR',
    usd_rate: data.usd_rate ?? '',
    operating_country: data.operating_country || 'ALL',
    tax_note: data.tax_note || '',
    footer_description: data.footer_description || '',
    return_policy: data.return_policy || '',
    enable_delivery: Boolean(data.enable_delivery),
    enable_wallet_payment: Boolean(data.enable_wallet_payment),
  }
  logoPreview.value = data.logo || ''
  faviconPreview.value = data.favicon || ''
}

async function saveSettings() {
  successMessage.value = ''
  const fd = new FormData()
  fd.append('store_name', form.value.store_name)
  fd.append('tagline', form.value.tagline || '')
  fd.append('whatsapp_number', form.value.whatsapp_number || '')
  fd.append('currency', form.value.currency)
  if (form.value.usd_rate !== '' && form.value.usd_rate !== null) {
    fd.append('usd_rate', String(form.value.usd_rate))
  }
  fd.append('operating_country', form.value.operating_country || 'ALL')
  fd.append('tax_note', form.value.tax_note || '')
  fd.append('footer_description', form.value.footer_description || '')
  fd.append('return_policy', form.value.return_policy || '')
  fd.append('enable_delivery', String(form.value.enable_delivery))
  fd.append('enable_wallet_payment', String(form.value.enable_wallet_payment))

  const file = Array.isArray(logoFile.value) ? logoFile.value[0] : logoFile.value
  if (file instanceof File) {
    fd.append('logo', file)
  }

  const fav = Array.isArray(faviconFile.value) ? faviconFile.value[0] : faviconFile.value
  if (fav instanceof File) {
    fd.append('favicon', fav)
  }

  const data = await dashboardStore.saveSettings(fd)
  logoPreview.value = data.logo || logoPreview.value
  faviconPreview.value = data.favicon || faviconPreview.value
  logoFile.value = null
  faviconFile.value = null
  successMessage.value = 'تم حفظ إعدادات المتجر وتطبيقها بنجاح.'
}

onMounted(loadSettings)
</script>

<style scoped>
.text-navy {
  color: #0D2240;
}
</style>

