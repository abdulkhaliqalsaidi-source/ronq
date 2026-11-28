import { ref } from 'vue'
import { defineStore } from 'pinia'
import { adminDashboardApi, adminSettingsApi } from '~/composables/useAdminApi'
import { useCatalogStore } from '~/stores/catalog'
import type { StoreSettings } from '~/types/catalog'

export const useAdminDashboardStore = defineStore('adminDashboard', () => {
  const loading = ref(false)
  const savingSettings = ref(false)
  const error = ref('')

  const overview = ref<Record<string, unknown>>({
    products: { total: 0, active: 0, with_offers: 0 },
    categories: { total: 0 },
    affiliate: { stores_active: 0, offers_active: 0, total_clicks: 0, today_clicks: 0 },
  })

  const auditLogs = ref<Array<Record<string, unknown>>>([])
  const settings = ref<StoreSettings | null>(null)

  async function fetchOverview() {
    loading.value = true
    error.value = ''
    try {
      const [overviewRes, logsRes] = await Promise.all([
        adminDashboardApi.getOverview(),
        adminDashboardApi.getAuditLogs({ page: 1 }),
      ])
      overview.value = overviewRes.data as Record<string, unknown>
      const logsData = logsRes.data as { results?: Array<Record<string, unknown>> } | Array<Record<string, unknown>>
      auditLogs.value = Array.isArray(logsData) ? logsData : logsData.results || []
    } catch (err) {
      const e = err as { userMessage?: string }
      error.value = e.userMessage || 'تعذر تحميل بيانات لوحة التحكم.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchAuditLogs(params: Record<string, unknown> = {}) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminDashboardApi.getAuditLogs(params)
      const typed = data as { results?: Array<Record<string, unknown>> } | Array<Record<string, unknown>>
      auditLogs.value = Array.isArray(typed) ? typed : typed.results || []
      return auditLogs.value
    } catch (err) {
      const e = err as { userMessage?: string }
      error.value = e.userMessage || 'تعذر تحميل سجل التدقيق.'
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
      settings.value = data as unknown as StoreSettings
      return settings.value
    } catch (err) {
      const e = err as { userMessage?: string }
      error.value = e.userMessage || 'تعذر تحميل إعدادات المتجر.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveSettings(formData: Record<string, unknown> | FormData) {
    savingSettings.value = true
    error.value = ''
    try {
      const { data } = await adminSettingsApi.update(formData)
      const updated = data as unknown as StoreSettings
      settings.value = updated
      const catalogStore = useCatalogStore()
      catalogStore.storeSettings = updated
      return updated
    } catch (err) {
      const e = err as { userMessage?: string }
      error.value = e.userMessage || 'تعذر حفظ الإعدادات.'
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
    auditLogs,
    settings,
    fetchOverview,
    fetchAuditLogs,
    fetchSettings,
    saveSettings,
  }
})
