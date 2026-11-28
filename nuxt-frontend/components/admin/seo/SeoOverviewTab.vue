<script setup>
import { computed, onMounted, shallowRef } from 'vue'
import { seoAdminApi } from '~/composables/useAdminApi'
import { useSeoAdmin } from '~/composables/useSeoAdmin'

const emit = defineEmits(['switch-tab', 'scan-completed'])

const { overviewData, loadingOverview, fetchOverview, formatDateTime } = useSeoAdmin()
const runningQuickScan = shallowRef(false)
const scanNotice = shallowRef('')
const scanError = shallowRef('')

const kpiPrimaryCards = computed(() => {
  const c = overviewData.value?.counts || {}
  const i = overviewData.value?.issues || {}
  return [
    { label: 'الصفحات القابلة للفهرسة', value: c.indexable_pages ?? 0, icon: 'mdi-file-check-outline', color: '#0E8A47', bg: '#ECFDF3' },
    { label: 'إجمالي المنتجات', value: c.products ?? 0, icon: 'mdi-package-variant-closed', color: '#4A1942', bg: '#FDF0F8' },
    { label: 'إجمالي التصنيفات', value: c.categories ?? 0, icon: 'mdi-shape-outline', color: '#8B4A6B', bg: '#F9EEF5' },
    { label: 'إجمالي المقالات', value: c.articles ?? 0, icon: 'mdi-book-open-page-variant-outline', color: '#B45309', bg: '#FDF8F0' },
    { label: 'صفحات بدون SEO Title', value: i.missing_seo_title ?? 0, icon: 'mdi-format-title', color: '#C0392B', bg: '#FEF2F2' },
    { label: 'صفحات بدون Meta Description', value: i.missing_meta_description ?? 0, icon: 'mdi-text-box-remove-outline', color: '#C0392B', bg: '#FEF2F2' },
    { label: 'مشكلات Canonical', value: i.canonical_issues ?? 0, icon: 'mdi-link-off', color: '#D97706', bg: '#FFFBEB' },
    { label: 'صفحات Duplicate Content', value: i.duplicate_content ?? 0, icon: 'mdi-content-duplicate', color: '#D97706', bg: '#FFFBEB' },
    { label: 'أخطاء Structured Data', value: i.structured_data_errors ?? 0, icon: 'mdi-code-json', color: '#C0392B', bg: '#FEF2F2' },
    { label: 'صفحات بروابط معطلة', value: i.broken_links ?? 0, icon: 'mdi-link-variant-off', color: '#C0392B', bg: '#FEF2F2' },
    { label: 'صفحات بدون H1', value: i.missing_h1 ?? 0, icon: 'mdi-format-header-1', color: '#D97706', bg: '#FFFBEB' },
    { label: 'صور دون Alt Text', value: i.images_missing_alt ?? 0, icon: 'mdi-image-off-outline', color: '#D97706', bg: '#FFFBEB' },
    { label: 'صفحات بمحتوى ضعيف', value: i.thin_content ?? 0, icon: 'mdi-file-document-alert-outline', color: '#B45309', bg: '#FDF8F0' },
  ]
})

const systemHealthCards = computed(() => {
  const integ = overviewData.value?.integrations || {}
  const sitemap = integ.sitemap || {}
  const robots = integ.robots || {}
  const gsc = integ.gsc || {}
  const cwv = integ.cwv || {}
  const mobileCwv = cwv.mobile_field || cwv.mobile_lab

  return [
    {
      label: 'حالة Sitemap',
      statusText: sitemap.ok ? `نشط (${sitemap.total_urls ?? 0} رابط)` : 'يتطلب مراجعة أو معطل',
      ok: Boolean(sitemap.ok),
      icon: 'mdi-sitemap-outline',
      tab: 'sitemaps',
    },
    {
      label: 'حالة Robots.txt',
      statusText: robots.ok ? 'مفتوح للفهرسة' : 'يمنع صفحات مهمة',
      ok: Boolean(robots.ok),
      icon: 'mdi-robot-outline',
      tab: 'sitemaps',
    },
    {
      label: 'Google Search Console',
      statusText: gsc.configured ? `مرتبط (${formatDateTime(gsc.last_synced_at)})` : 'يتطلب إعداداً يدوياً',
      ok: Boolean(gsc.configured),
      icon: 'mdi-google',
      tab: 'gsc',
    },
    {
      label: 'Core Web Vitals',
      statusText: mobileCwv
        ? `${mobileCwv.status} (LCP ${Math.round(mobileCwv.lcp_ms || 0)}ms)`
        : 'لا تتوفر قياسات بعد',
      ok: mobileCwv?.status === 'good',
      icon: 'mdi-speedometer',
      tab: 'cwv',
    },
  ]
})

const chartPoints = computed(() => {
  const rows = overviewData.value?.history_chart || []
  if (!rows.length) return { polyline: '', points: [], labels: [] }
  const width = 560
  const height = 160
  const pad = 20
  const maxIdx = Math.max(1, rows.length - 1)
  const pts = rows.map((row, idx) => {
    const x = pad + (idx / maxIdx) * (width - pad * 2)
    const score = Math.max(0, Math.min(100, Number(row.avg_seo_score || 0)))
    const y = height - pad - (score / 100) * (height - pad * 2)
    return {
      x: Math.round(x),
      y: Math.round(y),
      score: Math.round(score),
      date: new Date(row.recorded_at).toLocaleDateString('ar-SA', { month: 'short', day: 'numeric' }),
      indexable: row.total_indexable_pages,
    }
  })
  return {
    polyline: pts.map((p) => `${p.x},${p.y}`).join(' '),
    points: pts,
  }
})

const severityBars = computed(() => {
  const sev = overviewData.value?.alerts_summary?.by_severity || {}
  const items = [
    { key: 'critical', label: 'حرج (Critical)', count: sev.critical || 0, color: '#C0392B' },
    { key: 'high', label: 'عالي (High)', count: sev.high || 0, color: '#D97706' },
    { key: 'medium', label: 'متوسط (Medium)', count: sev.medium || 0, color: '#B45309' },
    { key: 'low', label: 'منخفض (Low)', count: sev.low || 0, color: '#8B4A6B' },
  ]
  const maxVal = Math.max(1, ...items.map((x) => x.count))
  return items.map((x) => ({ ...x, pct: Math.round((x.count / maxVal) * 100) }))
})

async function runQuickFullAudit() {
  runningQuickScan.value = true
  scanNotice.value = ''
  scanError.value = ''
  try {
    const { data } = await seoAdminApi.runAudit({ target_scope: 'full_site', immediate: true })
    scanNotice.value = `تم الفحص الشامل (#${data.scan_run.id}): ${data.scan_run.pages_scanned} صفحة — النتيجة ${data.scan_run.score}/100.`
    await fetchOverview()
    emit('scan-completed')
  } catch (err) {
    scanError.value = err?.userMessage || 'تعذر تشغيل الفحص الشامل.'
  } finally {
    runningQuickScan.value = false
  }
}

onMounted(fetchOverview)
</script>

<template>
  <div>
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h2 class="text-h6 font-weight-black text-navy mb-1">ملخص صحة SEO المباشر</h2>
        <p class="text-caption text-grey-darken-1 mb-0">
          جميع المؤشرات مستخرجة مباشرة من قاعدة البيانات ونتائج الفحص الفعلي لـ HTML الصفحات
          <span v-if="overviewData?.latest_scan">
            · آخر فحص: {{ formatDateTime(overviewData.latest_scan.started_at) }} (الدرجة {{ overviewData.latest_scan.score }}/100)
          </span>
        </p>
      </div>
      <div class="d-flex flex-wrap ga-2">
        <v-btn variant="outlined" color="#4A1942" prepend-icon="mdi-refresh" :loading="loadingOverview" @click="fetchOverview">
          تحديث
        </v-btn>
        <v-btn color="#4A1942" class="text-white font-weight-bold" prepend-icon="mdi-radar" :loading="runningQuickScan" @click="runQuickFullAudit">
          تشغيل فحص شامل الآن
        </v-btn>
      </div>
    </div>

    <v-alert v-if="scanNotice" type="success" variant="tonal" closable class="mb-4" @click:close="scanNotice = ''">{{ scanNotice }}</v-alert>
    <v-alert v-if="scanError" type="error" variant="tonal" closable class="mb-4" @click:close="scanError = ''">{{ scanError }}</v-alert>

    <!-- System Integration Status Row (Items 14-17) -->
    <v-row class="mb-5">
      <v-col v-for="item in systemHealthCards" :key="item.label" cols="12" sm="6" lg="3">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100 cursor-pointer" @click="emit('switch-tab', item.tab)">
          <div class="d-flex align-center justify-space-between mb-2">
            <span class="text-caption font-weight-bold text-grey-darken-1">{{ item.label }}</span>
            <v-icon :color="item.ok ? 'success' : 'warning'" size="20">{{ item.icon }}</v-icon>
          </div>
          <div class="text-body-2 font-weight-black" :class="item.ok ? 'text-success' : 'text-warning'">
            {{ item.statusText }}
          </div>
        </v-card>
      </v-col>
    </v-row>

    <!-- 13 Core SEO KPIs Grid -->
    <v-row class="mb-6">
      <v-col v-for="card in kpiPrimaryCards" :key="card.label" cols="6" sm="4" md="3" lg="2">
        <v-card rounded="lg" elevation="0" class="pa-3 border h-100">
          <div class="d-flex align-center justify-space-between mb-2">
            <v-avatar :color="card.bg" size="32" rounded="md">
              <v-icon :color="card.color" size="18">{{ card.icon }}</v-icon>
            </v-avatar>
            <span class="text-h5 font-weight-black text-navy tabular-nums">
              <v-skeleton-loader v-if="loadingOverview" type="text" width="36" />
              <template v-else>{{ card.value }}</template>
            </span>
          </div>
          <div class="text-caption font-weight-bold text-grey-darken-2 lh-sm">{{ card.label }}</div>
        </v-card>
      </v-col>
    </v-row>

    <!-- Historical Trend & Alerts Breakdown Charts -->
    <v-row>
      <v-col cols="12" md="7">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h3 class="text-subtitle-1 font-weight-bold text-navy mb-0">تطور درجة صحة SEO بمرور الوقت</h3>
            <v-chip size="x-small" color="#4A1942" variant="tonal">بيانات فحوصات فعلية</v-chip>
          </div>
          <div v-if="!chartPoints.points.length" class="text-center py-8 text-caption text-grey">
            لم تُسجّل لقطات تاريخية بعد. شغّل أول فحص شامل لرسم تطور الأداء الفعلي.
          </div>
          <div v-else class="overflow-x-auto">
            <svg viewBox="0 0 560 180" class="w-100" style="min-width: 360px; max-height: 200px;" role="img" aria-label="مخطط تطور درجة SEO">
              <line x1="20" y1="20" x2="540" y2="20" stroke="#EFEFEF" stroke-dasharray="4" />
              <line x1="20" y1="90" x2="540" y2="90" stroke="#EFEFEF" stroke-dasharray="4" />
              <line x1="20" y1="140" x2="540" y2="140" stroke="#E0E0E0" />
              <polyline fill="none" stroke="#9E1F63" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" :points="chartPoints.polyline" />
              <g v-for="(pt, idx) in chartPoints.points" :key="idx">
                <circle :cx="pt.x" :cy="pt.y" r="4.5" fill="#4A1942" stroke="#FFFFFF" stroke-width="1.5" />
                <text :x="pt.x" :y="pt.y - 9" text-anchor="middle" font-size="10" fill="#4A1942" font-weight="bold">{{ pt.score }}</text>
                <text :x="pt.x" y="168" text-anchor="middle" font-size="9" fill="#767676">{{ pt.date }}</text>
              </g>
            </svg>
          </div>
        </v-card>
      </v-col>

      <v-col cols="12" md="5">
        <v-card rounded="lg" elevation="0" class="pa-4 border h-100">
          <div class="d-flex justify-space-between align-center mb-3">
            <h3 class="text-subtitle-1 font-weight-bold text-navy mb-0">توزيع التنبيهات المفتوحة حسب الخطورة</h3>
            <v-btn size="x-small" variant="text" color="#8B4A6B" @click="emit('switch-tab', 'alerts')">عرض التنبيهات</v-btn>
          </div>
          <div v-for="bar in severityBars" :key="bar.key" class="mb-3">
            <div class="d-flex justify-space-between text-caption font-weight-bold mb-1">
              <span>{{ bar.label }}</span>
              <span class="tabular-nums">{{ bar.count }}</span>
            </div>
            <v-progress-linear :model-value="bar.count ? Math.max(6, bar.pct) : 0" :color="bar.color" height="8" rounded />
          </div>
          <v-divider class="my-3" />
          <div class="d-flex justify-space-between text-caption text-grey-darken-1">
            <span>توصيات بانتظار المراجعة: <strong>{{ overviewData?.alerts_summary?.pending_recommendations ?? 0 }}</strong></span>
            <span>إشعارات غير مقروءة: <strong>{{ overviewData?.alerts_summary?.unread_notifications ?? 0 }}</strong></span>
          </div>
        </v-card>
      </v-col>
    </v-row>
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
.cursor-pointer { cursor: pointer; }
.lh-sm { line-height: 1.35; }
</style>
