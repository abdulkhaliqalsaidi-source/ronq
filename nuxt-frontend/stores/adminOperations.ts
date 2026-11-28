import { ref } from 'vue'
import { defineStore } from 'pinia'
import { adminCmsApi, adminMarketingApi, adminNotificationsApi } from '~/composables/useAdminApi'

type MarketingTab = 'reviews' | 'subscribers'
type CmsTab = 'heroBanners' | 'promoBanners' | 'pages' | 'faqs'
type NotificationsTab = 'templates' | 'logs'

export const useAdminOperationsStore = defineStore('adminOperations', () => {
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')

  const reviews = ref<Array<Record<string, unknown>>>([])
  const subscribers = ref<Array<Record<string, unknown>>>([])
  const cmsItems = ref<Array<Record<string, unknown>>>([])
  const templates = ref<Array<Record<string, unknown>>>([])
  const notificationLogs = ref<Array<Record<string, unknown>>>([])

  async function fetchMarketing(tab: MarketingTab, params: Record<string, unknown> = {}) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminMarketingApi[tab].list(params)
      const list = Array.isArray(data) ? data : (data as { results?: Array<Record<string, unknown>> }).results || []
      if (tab === 'reviews') reviews.value = list
      else subscribers.value = list
      return list
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر تحميل بيانات التسويق.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveMarketing(resource: MarketingTab, id: number | null | undefined, payload: Record<string, unknown>) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminMarketingApi[resource].update(id, payload)
      else await adminMarketingApi[resource].create(payload)
      await fetchMarketing(resource)
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر الحفظ.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function removeMarketing(resource: MarketingTab, id: number) {
    await adminMarketingApi[resource].remove(id)
    await fetchMarketing(resource)
  }

  async function fetchCms(tab: CmsTab) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminCmsApi[tab].list()
      const list = Array.isArray(data) ? data : (data as { results?: Array<Record<string, unknown>> }).results || []
      cmsItems.value = list
      return list
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر تحميل بيانات المحتوى.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveCms(tab: CmsTab, id: number | null | undefined, payload: Record<string, unknown> | FormData) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminCmsApi[tab].update(id, payload)
      else await adminCmsApi[tab].create(payload)
      await fetchCms(tab)
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر حفظ العنصر.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function removeCms(tab: CmsTab, id: number) {
    await adminCmsApi[tab].remove(id)
    await fetchCms(tab)
  }

  async function fetchNotifications(tab: NotificationsTab) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminNotificationsApi[tab].list()
      const list = Array.isArray(data) ? data : (data as { results?: Array<Record<string, unknown>> }).results || []
      if (tab === 'templates') templates.value = list
      else notificationLogs.value = list
      return list
    } finally {
      loading.value = false
    }
  }

  async function updateTemplate(id: number, payload: Record<string, unknown>) {
    saving.value = true
    try {
      await adminNotificationsApi.templates.update(id, payload)
      await fetchNotifications('templates')
    } finally {
      saving.value = false
    }
  }

  return {
    loading,
    saving,
    error,
    reviews,
    subscribers,
    cmsItems,
    templates,
    notificationLogs,
    fetchMarketing,
    saveMarketing,
    removeMarketing,
    fetchCms,
    saveCms,
    removeCms,
    fetchNotifications,
    updateTemplate,
  }
})
