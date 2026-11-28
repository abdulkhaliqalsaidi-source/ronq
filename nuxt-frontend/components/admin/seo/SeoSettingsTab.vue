<script setup>
import { onMounted, ref, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const loading = shallowRef(false)
const saving = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const form = ref({
  public_base_url: 'https://rawnaq.sa',
  site_indexing_enabled: true,
  default_title_template: '{title} | {store_name}',
  homepage_seo_title: '',
  homepage_seo_description: '',
  homepage_canonical_url: '',
  homepage_robots: 'index, follow',
  robots_txt_content: '',
  sitemap_enabled: true,
  sitemap_include_products: true,
  sitemap_include_categories: true,
  sitemap_include_brands: true,
  sitemap_include_articles: true,
  sitemap_include_pages: true,
  affiliate_disclosure_required: true,
  affiliate_disclosure_text: '',
  auto_audit_frequency: 'daily',
  audit_on_product_change: true,
  audit_on_category_change: true,
  audit_on_article_publish: true,
  audit_rate_limit_seconds: 60,
  crawl_request_delay_ms: 100,
  max_pages_per_audit: 200,
  enable_playwright_csr_audit: false,
  notify_dashboard: true,
  notify_email_enabled: false,
  notify_email_recipients: '',
  notify_telegram_enabled: false,
  telegram_bot_token: '',
  telegram_chat_id: '',
  notify_min_severity: 'high',
  gsc_enabled: false,
  gsc_site_url: '',
  gsc_credentials_json: '',
  gsc_oauth_client_id: '',
  gsc_oauth_client_secret: '',
  gsc_oauth_refresh_token: '',
  psi_enabled: false,
  psi_api_key: '',
})
const secretFlags = ref({
  has_telegram_token: false,
  has_gsc_credentials: false,
  has_gsc_oauth: false,
  has_psi_api_key: false,
})

async function loadSettings() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.getSettings()
    Object.keys(form.value).forEach((k) => {
      if (data[k] !== undefined) form.value[k] = data[k]
    })
    secretFlags.value = {
      has_telegram_token: Boolean(data.has_telegram_token),
      has_gsc_credentials: Boolean(data.has_gsc_credentials),
      has_gsc_oauth: Boolean(data.has_gsc_oauth),
      has_psi_api_key: Boolean(data.has_psi_api_key),
    }
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل إعدادات SEO.'
  } finally {
    loading.value = false
  }
}

async function saveSettings() {
  saving.value = true
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.updateSettings(form.value)
    secretFlags.value = {
      has_telegram_token: Boolean(data.has_telegram_token),
      has_gsc_credentials: Boolean(data.has_gsc_credentials),
      has_gsc_oauth: Boolean(data.has_gsc_oauth),
      has_psi_api_key: Boolean(data.has_psi_api_key),
    }
    form.value.telegram_bot_token = ''
    form.value.gsc_credentials_json = ''
    form.value.gsc_oauth_client_secret = ''
    form.value.gsc_oauth_refresh_token = ''
    form.value.psi_api_key = ''
    noticeMessage.value = 'تم حفظ إعدادات SEO والجدولة والتنبيهات بنجاح.'
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر حفظ الإعدادات.'
  } finally {
    saving.value = false
  }
}

onMounted(loadSettings)
</script>

<template>
  <div>
    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>
    <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" class="mb-4" />

    <v-row>
      <!-- General, Indexing & Robots -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border h-100">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-4">الإعدادات العامة والفهرسة و Robots.txt</h2>
          <v-text-field v-model="form.public_base_url" label="الرابط الأساسي العام للموقع" dir="ltr" variant="outlined" class="mb-3" />
          <v-switch v-model="form.site_indexing_enabled" label="السماح لمحركات البحث بفهرسة الموقع" color="success" class="mb-2" />
          <v-text-field v-model="form.default_title_template" label="قالب العنوان الافتراضي" variant="outlined" class="mb-3" />
          <v-text-field v-model="form.homepage_seo_title" label="عنوان SEO للصفحة الرئيسية" variant="outlined" class="mb-3" />
          <v-textarea v-model="form.homepage_seo_description" label="وصف Meta للصفحة الرئيسية" rows="2" variant="outlined" class="mb-3" />
          <v-textarea v-model="form.robots_txt_content" label="قواعد Robots.txt" rows="5" dir="ltr" variant="outlined" class="mb-3" />
          <v-textarea v-model="form.affiliate_disclosure_text" label="نص الإفصاح عن التسويق بالعمولة" rows="2" variant="outlined" />
        </v-card>
      </v-col>

      <!-- Sitemap, Automation & Scheduling -->
      <v-col cols="12" md="6">
        <v-card rounded="lg" elevation="0" class="pa-5 border mb-5">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-3">إعدادات Sitemap والجدولة التلقائية</h2>
          <div class="d-flex flex-wrap ga-4 mb-3">
            <v-switch v-model="form.sitemap_enabled" label="تفعيل Sitemap" color="#4A1942" hide-details />
            <v-switch v-model="form.sitemap_include_products" label="المنتجات" color="#4A1942" hide-details />
            <v-switch v-model="form.sitemap_include_categories" label="التصنيفات" color="#4A1942" hide-details />
            <v-switch v-model="form.sitemap_include_articles" label="المقالات" color="#4A1942" hide-details />
            <v-switch v-model="form.sitemap_include_pages" label="الصفحات الثابتة والهبوط" color="#4A1942" hide-details />
          </div>
          <v-select
            v-model="form.auto_audit_frequency"
            :items="[{ title: 'يومي (Celery Beat)', value: 'daily' }, { title: 'أسبوعي', value: 'weekly' }, { title: 'شهري', value: 'monthly' }, { title: 'معطل', value: 'disabled' }]"
            label="تكرار الفحص المجدول"
            variant="outlined"
            class="mb-3"
          />
          <v-switch v-model="form.audit_on_product_change" label="فحص تلقائي عند إضافة أو تعديل منتج" color="#4A1942" hide-details />
          <v-switch v-model="form.audit_on_category_change" label="فحص تلقائي عند تعديل تصنيف" color="#4A1942" hide-details />
          <v-switch v-model="form.audit_on_article_publish" label="فحص تلقائي عند نشر مقال" color="#4A1942" hide-details />
          <v-row dense class="mt-2">
            <v-col cols="4"><v-text-field v-model.number="form.audit_rate_limit_seconds" type="number" label="تهدئة التكرار (ث)" variant="outlined" density="compact" /></v-col>
            <v-col cols="4"><v-text-field v-model.number="form.crawl_request_delay_ms" type="number" label="تأخير الزحف (ms)" variant="outlined" density="compact" /></v-col>
            <v-col cols="4"><v-text-field v-model.number="form.max_pages_per_audit" type="number" label="أقصى صفحات" variant="outlined" density="compact" /></v-col>
          </v-row>
        </v-card>

        <v-card rounded="lg" elevation="0" class="pa-5 border">
          <h2 class="text-subtitle-1 font-weight-black text-navy mb-3">التنبيهات والتكاملات الخارجية</h2>
          <v-switch v-model="form.notify_email_enabled" label="تفعيل إشعارات البريد الإلكتروني (بعد توفر SMTP)" color="#4A1942" hide-details />
          <v-text-field v-if="form.notify_email_enabled" v-model="form.notify_email_recipients" label="بريد المستلمين (مفصول بفاصلة)" variant="outlined" density="compact" class="my-2" />
          <v-switch v-model="form.notify_telegram_enabled" label="تفعيل إشعارات تيليجرام (بموافقة المدير)" color="#4A1942" hide-details />
          <v-row v-if="form.notify_telegram_enabled" dense class="my-1">
            <v-col cols="6"><v-text-field v-model="form.telegram_bot_token" :label="secretFlags.has_telegram_token ? 'Bot Token (محفوظ - أدخل للتغيير)' : 'Telegram Bot Token'" type="password" variant="outlined" density="compact" /></v-col>
            <v-col cols="6"><v-text-field v-model="form.telegram_chat_id" label="Telegram Chat ID" variant="outlined" density="compact" /></v-col>
          </v-row>
          <v-divider class="my-3" />
          <v-switch v-model="form.gsc_enabled" label="تفعيل ربط Google Search Console" color="#4A1942" hide-details />
          <v-text-field v-model="form.gsc_site_url" label="خاصية الموقع (مثال: sc-domain:rawnaq.sa أو https://rawnaq.sa/)" dir="ltr" variant="outlined" density="compact" class="my-2" />
          <v-textarea v-model="form.gsc_credentials_json" :label="secretFlags.has_gsc_credentials ? 'Service Account JSON (محفوظ - الصق لاستبداله)' : 'Service Account JSON'" rows="2" dir="ltr" variant="outlined" density="compact" class="mb-2" />
          <v-switch v-model="form.psi_enabled" label="تفعيل PageSpeed Insights / Core Web Vitals" color="#4A1942" hide-details />
          <v-text-field v-model="form.psi_api_key" :label="secretFlags.has_psi_api_key ? 'PageSpeed API Key (محفوظ)' : 'PageSpeed API Key (اختياري/موصى به)'" type="password" variant="outlined" density="compact" class="mt-2" />
        </v-card>
      </v-col>
    </v-row>

    <div class="d-flex justify-end mt-5">
      <v-btn color="#4A1942" size="large" class="text-white font-weight-bold px-8" prepend-icon="mdi-content-save-outline" :loading="saving" @click="saveSettings">
        حفظ جميع إعدادات SEO
      </v-btn>
    </div>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
