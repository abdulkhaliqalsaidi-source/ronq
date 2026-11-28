<script setup lang="ts">
import { ref, watch } from 'vue'
import { useSeoAdmin } from '~/composables/useSeoAdmin'
import SeoOverviewTab from '~/components/admin/seo/SeoOverviewTab.vue'
import SeoAuditTab from '~/components/admin/seo/SeoAuditTab.vue'
import SeoAlertsTab from '~/components/admin/seo/SeoAlertsTab.vue'
import SeoRecommendationsTab from '~/components/admin/seo/SeoRecommendationsTab.vue'
import SeoProductsTab from '~/components/admin/seo/SeoProductsTab.vue'
import SeoCategoriesTab from '~/components/admin/seo/SeoCategoriesTab.vue'
import SeoArticlesTab from '~/components/admin/seo/SeoArticlesTab.vue'
import SeoSitemapsTab from '~/components/admin/seo/SeoSitemapsTab.vue'
import SeoStructuredDataTab from '~/components/admin/seo/SeoStructuredDataTab.vue'
import SeoSearchConsoleTab from '~/components/admin/seo/SeoSearchConsoleTab.vue'
import SeoWebVitalsTab from '~/components/admin/seo/SeoWebVitalsTab.vue'
import SeoScanHistoryTab from '~/components/admin/seo/SeoScanHistoryTab.vue'
import SeoNotificationsTab from '~/components/admin/seo/SeoNotificationsTab.vue'
import SeoSettingsTab from '~/components/admin/seo/SeoSettingsTab.vue'

definePageMeta({
  layout: 'admin',
  middleware: 'admin-auth',
  adminTitle: 'نظام إدارة وتحليل SEO',
})

useSeoMeta({
  title: 'نظام إدارة وتحليل SEO — رَوْنَق',
  robots: 'noindex, nofollow',
})

const route = useRoute()
const router = useRouter()
const { unreadCount, fetchOverview, refreshNotificationBadge } = useSeoAdmin()

const tabs = [
  { value: 'overview', label: 'نظرة عامة SEO', icon: 'mdi-view-dashboard-outline' },
  { value: 'audit', label: 'محرك الفحص', icon: 'mdi-radar' },
  { value: 'alerts', label: 'التنبيهات الذكية', icon: 'mdi-alert-circle-outline' },
  { value: 'recommendations', label: 'التوصيات الذكية', icon: 'mdi-lightbulb-on-outline' },
  { value: 'products', label: 'SEO المنتجات', icon: 'mdi-package-variant-closed' },
  { value: 'categories', label: 'SEO التصنيفات', icon: 'mdi-shape-outline' },
  { value: 'articles', label: 'SEO المقالات', icon: 'mdi-book-open-page-variant-outline' },
  { value: 'sitemaps', label: 'Sitemap و Robots', icon: 'mdi-sitemap-outline' },
  { value: 'structured-data', label: 'البيانات المنظمة', icon: 'mdi-code-json' },
  { value: 'gsc', label: 'Search Console', icon: 'mdi-google' },
  { value: 'cwv', label: 'Core Web Vitals', icon: 'mdi-speedometer' },
  { value: 'history', label: 'سجل الفحوصات', icon: 'mdi-history' },
  { value: 'notifications', label: 'مركز الإشعارات', icon: 'mdi-bell-outline' },
  { value: 'settings', label: 'إعدادات SEO', icon: 'mdi-cog-outline' },
]

const validTabValues = tabs.map((t) => t.value)
const activeTab = ref(validTabValues.includes(String(route.query.tab)) ? String(route.query.tab) : 'overview')

function handleTabSwitch(newTab: string) {
  if (validTabValues.includes(newTab)) activeTab.value = newTab
}

function handleDataChanged() {
  void fetchOverview()
  void refreshNotificationBadge()
}

watch(activeTab, (tab) => {
  void router.replace({ query: { ...route.query, tab } })
})

watch(() => route.query.tab, (tab) => {
  if (tab && validTabValues.includes(String(tab)) && activeTab.value !== String(tab)) {
    activeTab.value = String(tab)
  }
})
</script>

<template>
  <div class="seo-admin-workspace">
    <div class="d-flex flex-wrap justify-space-between align-center ga-3 mb-5">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">نظام إدارة وتحليل SEO المتقدم</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          مراقبة الفهرسة، الفحص الآلي لـ HTML الفعلي، التنبيهات الذكية، التوصيات المعتمدة، Search Console، وCore Web Vitals
        </p>
      </div>
      <v-btn variant="tonal" color="#4A1942" prepend-icon="mdi-bell-outline" @click="activeTab = 'notifications'">
        الإشعارات
        <v-badge v-if="unreadCount > 0" :content="unreadCount" color="error" inline class="ms-1" />
      </v-btn>
    </div>

    <v-card rounded="lg" elevation="0" class="border mb-5">
      <v-tabs v-model="activeTab" color="#8B4A6B" show-arrows>
        <v-tab v-for="tab in tabs" :key="tab.value" :value="tab.value" class="font-weight-bold text-caption">
          <v-icon size="17" start>{{ tab.icon }}</v-icon>
          {{ tab.label }}
        </v-tab>
      </v-tabs>
    </v-card>

    <SeoOverviewTab v-if="activeTab === 'overview'" @switch-tab="handleTabSwitch" @scan-completed="handleDataChanged" />
    <SeoAuditTab v-else-if="activeTab === 'audit'" @scan-completed="handleDataChanged" />
    <SeoAlertsTab v-else-if="activeTab === 'alerts'" @updated="handleDataChanged" />
    <SeoRecommendationsTab v-else-if="activeTab === 'recommendations'" @updated="handleDataChanged" />
    <SeoProductsTab v-else-if="activeTab === 'products'" />
    <SeoCategoriesTab v-else-if="activeTab === 'categories'" />
    <SeoArticlesTab v-else-if="activeTab === 'articles'" />
    <SeoSitemapsTab v-else-if="activeTab === 'sitemaps'" />
    <SeoStructuredDataTab v-else-if="activeTab === 'structured-data'" />
    <SeoSearchConsoleTab v-else-if="activeTab === 'gsc'" />
    <SeoWebVitalsTab v-else-if="activeTab === 'cwv'" />
    <SeoScanHistoryTab v-else-if="activeTab === 'history'" />
    <SeoNotificationsTab v-else-if="activeTab === 'notifications'" @updated="handleDataChanged" />
    <SeoSettingsTab v-else-if="activeTab === 'settings'" />
  </div>
</template>

<style scoped>
.text-navy { color: var(--midad-primary, #4A1942); }
</style>
