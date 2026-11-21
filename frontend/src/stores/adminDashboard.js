import { ref } from 'vue'
import { defineStore } from 'pinia'
import { adminAnalyticsApi, adminDashboardApi, adminSettingsApi } from '@/api/admin'
import { useCatalogStore } from '@/stores/catalog'

export const useAdminDashboardStore = defineStore('adminDashboard', () => {
  const loading = ref(false)
  const savingSettings = ref(false)
  const error = ref('')

  const overview = ref({
    products: { total: 0, active: 0, low_stock: 0 },
    categories: { total: 0 },
    orders: { total: 0, new: 0 },
    customers: { total: 0 },
  })

  const analytics = ref({
    total_revenue: '0.00',
    avg_order_value: '0.00',
    valid_orders_count: 0,
    status_breakdown: [],
    top_products: [],
  })

  const auditLogs = ref([])
  const settings = ref(null)

  async function fetchOverview() {
    loading.value = true
    error.value = ''
    try {
      const [overviewRes, analyticsRes, logsRes] = await Promise.all([
        adminDashboardApi.getOverview(),
        adminAnalyticsApi.getSummary(),
        adminDashboardApi.getAuditLogs({ page: 1 }),
      ])
      overview.value = overviewRes.data
      analytics.value = analyticsRes.data
      const logsData = logsRes.data
      auditLogs.value = Array.isArray(logsData) ? logsData : logsData.results || []
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل بيانات لوحة التحكم.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchAuditLogs(params = {}) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminDashboardApi.getAuditLogs(params)
      auditLogs.value = Array.isArray(data) ? data : data.results || []
      return auditLogs.value
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل سجل التدقيق.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchSettings() {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminSettingsApi.get()
      settings.value = data
      return data
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل إعدادات المتجر.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveSettings(formData) {
    savingSettings.value = true
    error.value = ''
    try {
      const { data } = await adminSettingsApi.update(formData)
      settings.value = data
      const catalogStore = useCatalogStore()
      catalogStore.storeSettings = data
      return data
    } catch (err) {
      error.value = err.userMessage || 'تعذر حفظ الإعدادات.'
      throw err
    } finally {
      savingSettings.value = false
    }
  }

  return {
    loading,
    savingSettings,
    error,
    overview,
    analytics,
    auditLogs,
    settings,
    fetchOverview,
    fetchAuditLogs,
    fetchSettings,
    saveSettings,
  }
})
