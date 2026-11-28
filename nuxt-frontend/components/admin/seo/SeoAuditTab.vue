<script setup>
import { onMounted, ref, shallowRef, watch } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'

const emit = defineEmits(['scan-completed'])

const loading = shallowRef(false)
const running = shallowRef(false)
const errorMessage = shallowRef('')
const noticeMessage = shallowRef('')

const targetScope = shallowRef('full_site')
const targetUrl = shallowRef('')
const crawlMode = shallowRef('auto')

const pageTypeFilter = shallowRef('')
const indexableFilter = shallowRef('')
const searchQuery = shallowRef('')
const page = shallowRef(1)
const totalCount = shallowRef(0)
const results = ref([])

const detailDialog = ref(false)
const selectedRow = ref(null)

const scopeOptions = [
  { title: 'الموقع بالكامل', value: 'full_site' },
  { title: 'المنتجات فقط', value: 'products' },
  { title: 'التصنيفات فقط', value: 'categories' },
  { title: 'المقالات فقط', value: 'articles' },
  { title: 'الصفحات الثابتة والهبوط', value: 'pages' },
  { title: 'رابط محدد', value: 'single_url' },
]

const pageTypeOptions = [
  { title: 'الكل', value: '' },
  { title: 'الرئيسية', value: 'home' },
  { title: 'منتج', value: 'product' },
  { title: 'تصنيف', value: 'category' },
  { title: 'علامة تجارية', value: 'brand' },
  { title: 'مقال', value: 'article' },
  { title: 'صفحة هبوط', value: 'landing' },
  { title: 'صفحة ثابتة', value: 'static' },
]

async function loadResults() {
  loading.value = true
  errorMessage.value = ''
  try {
    const { data } = await seoAdminApi.auditResults.list({
      page: page.value,
      page_type: pageTypeFilter.value || undefined,
      is_indexable: indexableFilter.value || undefined,
      search: searchQuery.value || undefined,
    })
    results.value = data.results ?? data ?? []
    totalCount.value = data.count ?? results.value.length
  } catch (err) {
    errorMessage.value = err?.userMessage || 'تعذر تحميل نتائج الفحص.'
  } finally {
    loading.value = false
  }
}

async function startAudit() {
  if (targetScope.value === 'single_url' && !targetUrl.value.trim()) {
    errorMessage.value = 'أدخل مسار الصفحة مثل /product/serum-name لفحصها.'
    return
  }
  running.value = true
  errorMessage.value = ''
  noticeMessage.value = ''
  try {
    const { data } = await seoAdminApi.runAudit({
      target_scope: targetScope.value,
      target_url: targetUrl.value.trim(),
      crawl_mode: crawlMode.value,
      immediate: true,
    })
    const run = data.scan_run
    noticeMessage.value = `اكتمل الفحص #${run.id}: ${run.pages_scanned} صفحة مفحوصة — ${run.issues_found} مشكلة — درجة الصحة ${run.score}/100.`
    page.value = 1
    await loadResults()
    emit('scan-completed')
  } catch (err) {
    errorMessage.value = err?.userMessage || 'فشل تشغيل محرك الفحص.'
  } finally {
    running.value = false
  }
}

function openDetails(row) {
  selectedRow.value = row
  detailDialog.value = true
}

watch([page, pageTypeFilter, indexableFilter], loadResults)
onMounted(loadResults)
</script>

<template>
  <div>
    <!-- Launch Audit Bar -->
    <v-card rounded="lg" elevation="0" class="pa-4 border mb-5">
      <h2 class="text-subtitle-1 font-weight-black text-navy mb-3">تشغيل محرك الفحص الآلي (20 قاعدة فحص HTML)</h2>
      <v-row dense align="center">
        <v-col cols="12" sm="4" md="3">
          <v-select v-model="targetScope" :items="scopeOptions" label="نطاق الفحص" density="compact" variant="outlined" hide-details />
        </v-col>
        <v-col v-if="targetScope === 'single_url'" cols="12" sm="5" md="4">
          <v-text-field v-model="targetUrl" label="مسار الصفحة (مثال: /product/...)" density="compact" variant="outlined" hide-details />
        </v-col>
        <v-col cols="12" sm="3" md="2">
          <v-select
            v-model="crawlMode"
            :items="[{ title: 'تلقائي', value: 'auto' }, { title: 'HTTP مباشر', value: 'http' }, { title: 'خادم SSR المحلي', value: 'internal' }]"
            label="وضع الجلب"
            density="compact"
            variant="outlined"
            hide-details
          />
        </v-col>
        <v-col cols="12" sm="4" md="3">
          <v-btn color="#4A1942" class="text-white font-weight-bold" block prepend-icon="mdi-play-circle-outline" :loading="running" @click="startAudit">
            بدء الفحص الآن
          </v-btn>
        </v-col>
      </v-row>
    </v-card>

    <v-alert v-if="noticeMessage" type="success" variant="tonal" closable class="mb-4" @click:close="noticeMessage = ''">{{ noticeMessage }}</v-alert>
    <v-alert v-if="errorMessage" type="error" variant="tonal" closable class="mb-4" @click:close="errorMessage = ''">{{ errorMessage }}</v-alert>

    <!-- Results Filters -->
    <v-card rounded="lg" elevation="0" class="border">
      <div class="pa-4 border-b d-flex flex-wrap align-center ga-3">
        <v-text-field
          v-model="searchQuery"
          placeholder="بحث بالمسار أو العنوان..."
          prepend-inner-icon="mdi-magnify"
          density="compact"
          variant="outlined"
          hide-details
          style="min-width: 220px; max-width: 300px;"
          @keyup.enter="page = 1; loadResults()"
        />
        <v-select v-model="pageTypeFilter" :items="pageTypeOptions" label="نوع الصفحة" density="compact" variant="outlined" hide-details style="max-width: 180px;" />
        <v-select
          v-model="indexableFilter"
          :items="[{ title: 'كل الحالات', value: '' }, { title: 'قابلة للفهرسة', value: 'true' }, { title: 'غير قابلة للفهرسة', value: 'false' }]"
          label="القابلية للفهرسة"
          density="compact"
          variant="outlined"
          hide-details
          style="max-width: 190px;"
        />
        <v-btn variant="tonal" color="#4A1942" size="small" @click="page = 1; loadResults()">تطبيق</v-btn>
      </div>

      <v-progress-linear v-if="loading" indeterminate color="#8B4A6B" />

      <v-table density="comfortable">
        <thead>
          <tr>
            <th class="text-start">المسار</th>
            <th class="text-start">النوع</th>
            <th class="text-start">HTTP</th>
            <th class="text-start">الفهرسة</th>
            <th class="text-start">H1 / كلمات</th>
            <th class="text-start">Schema / Alt</th>
            <th class="text-start">النتيجة</th>
            <th class="text-start">تفاصيل</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="!loading && !results.length">
            <td colspan="8" class="text-center text-grey py-8">لا توجد نتائج فحص بعد. شغّل الفحص أعلاه لعرض التقرير التفصيلي.</td>
          </tr>
          <tr v-for="row in results" :key="row.id">
            <td>
              <div class="font-weight-bold text-navy text-caption" dir="ltr">{{ row.url_path }}</div>
              <div class="text-caption text-grey text-truncate" style="max-width: 240px;">{{ row.title || 'بدون عنوان' }}</div>
            </td>
            <td><v-chip size="x-small" variant="tonal">{{ row.page_type }}</v-chip></td>
            <td><v-chip size="x-small" :color="row.http_status === 200 ? 'success' : 'error'" variant="tonal">{{ row.http_status }}</v-chip></td>
            <td>
              <v-chip size="x-small" :color="row.is_indexable ? 'success' : 'error'" variant="tonal">
                {{ row.is_indexable ? 'Indexable' : 'Blocked' }}
              </v-chip>
            </td>
            <td class="text-caption">H1: {{ row.h1_count }} · {{ row.word_count }} كلمة</td>
            <td class="text-caption">
              <span :class="row.structured_data_valid ? 'text-success' : 'text-error'">SD: {{ row.structured_data_valid ? 'صالح' : 'خطأ' }}</span>
              ·
              <span :class="row.images_missing_alt === 0 ? 'text-success' : 'text-warning'">Alt ناقص: {{ row.images_missing_alt }}</span>
            </td>
            <td>
              <v-chip size="x-small" :color="row.seo_score >= 85 ? 'success' : row.seo_score >= 60 ? 'warning' : 'error'" variant="flat" class="font-weight-bold">
                {{ row.seo_score }}/100
              </v-chip>
            </td>
            <td>
              <v-btn size="x-small" variant="text" color="#4A1942" @click="openDetails(row)">فحص 20 نقطة</v-btn>
            </td>
          </tr>
        </tbody>
      </v-table>
      <v-pagination v-if="totalCount > 24" v-model="page" :length="Math.ceil(totalCount / 24)" density="comfortable" class="py-3" />
    </v-card>

    <!-- 20-Point Page Detail Dialog -->
    <v-dialog v-model="detailDialog" max-width="760">
      <v-card v-if="selectedRow" rounded="lg" class="pa-5">
        <div class="d-flex justify-space-between align-center mb-3">
          <div>
            <h3 class="text-h6 font-weight-black text-navy mb-0" dir="ltr">{{ selectedRow.url_path }}</h3>
            <span class="text-caption text-grey">وضع العرض المفحوص: {{ selectedRow.render_mode }} · زمن الاستجابة: {{ selectedRow.response_time_ms }} ms</span>
          </div>
          <v-btn icon="mdi-close" variant="text" size="small" @click="detailDialog = false" />
        </div>

        <v-alert v-if="selectedRow.raw_checks?.limitations?.length" type="info" variant="tonal" density="compact" class="mb-4">
          <strong>قيود الفحص:</strong> {{ selectedRow.raw_checks.limitations.join(' — ') }}
        </v-alert>

        <v-row dense class="text-body-2">
          <v-col cols="12" sm="6"><strong>Title ({{ selectedRow.title_length }}):</strong> {{ selectedRow.title || '—' }}</v-col>
          <v-col cols="12" sm="6"><strong>Canonical:</strong> <span dir="ltr">{{ selectedRow.canonical_url || 'مفقود' }}</span></v-col>
          <v-col cols="12"><strong>Meta Description ({{ selectedRow.meta_description_length }}):</strong> {{ selectedRow.meta_description || 'مفقود' }}</v-col>
          <v-col cols="12" sm="6"><strong>Robots Meta:</strong> {{ selectedRow.robots_meta || 'غير محدد' }}</v-col>
          <v-col cols="12" sm="6"><strong>تسلسل العناوين:</strong> {{ selectedRow.heading_hierarchy_valid ? 'سليم' : 'يوجد خلل' }}</v-col>
          <v-col cols="12" sm="6"><strong>روابط داخلية:</strong> {{ selectedRow.internal_links_count }} (معطلة: {{ selectedRow.broken_links_count }})</v-col>
          <v-col cols="12" sm="6"><strong>روابط أفلييت:</strong> {{ selectedRow.affiliate_links_count }} (بلا sponsored: {{ selectedRow.affiliate_links_missing_sponsored }})</v-col>
          <v-col cols="12" sm="6"><strong>Breadcrumbs:</strong> {{ selectedRow.has_breadcrumbs ? 'متوفر' : 'مفقود' }}</v-col>
          <v-col cols="12" sm="6"><strong>إفصاح العمولة:</strong> {{ selectedRow.has_affiliate_disclosure ? 'متوفر' : 'غير مرصود' }}</v-col>
          <v-col cols="12"><strong>Structured Data:</strong> {{ selectedRow.structured_data_types?.join(', ') || 'لا يوجد' }}</v-col>
          <v-col v-if="selectedRow.structured_data_errors?.length" cols="12" class="text-error">
            <strong>أخطاء Schema:</strong> {{ selectedRow.structured_data_errors.join(' | ') }}
          </v-col>
        </v-row>
      </v-card>
    </v-dialog>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
