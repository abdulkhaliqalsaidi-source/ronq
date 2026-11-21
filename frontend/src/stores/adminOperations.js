import { ref } from 'vue'
import { defineStore } from 'pinia'
import {
  adminCmsApi,
  adminMarketingApi,
  adminNotificationsApi,
  adminServicesApi,
} from '@/api/admin'

export const useAdminOperationsStore = defineStore('adminOperations', () => {
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')

  // Marketing
  const coupons = ref([])
  const customers = ref([])
  const reviews = ref([])
  const subscribers = ref([])

  // CMS
  const cmsItems = ref([])

  // Services
  const b2bQuotes = ref([])
  const tradeInQuotes = ref([])
  const repairTickets = ref([])

  // Notifications
  const templates = ref([])
  const notificationLogs = ref([])

  async function fetchMarketing(tab, params = {}) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminMarketingApi[tab].list(params)
      const list = Array.isArray(data) ? data : data.results || []
      if (tab === 'coupons') coupons.value = list
      else if (tab === 'customers') customers.value = list
      else if (tab === 'reviews') reviews.value = list
      else subscribers.value = list
      return list
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل بيانات التسويق.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveMarketing(resource, id, payload) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminMarketingApi[resource].update(id, payload)
      else await adminMarketingApi[resource].create(payload)
      await fetchMarketing(resource)
    } catch (err) {
      error.value = err.userMessage || 'تعذر الحفظ.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function removeMarketing(resource, id) {
    await adminMarketingApi[resource].remove(id)
    await fetchMarketing(resource)
  }

  async function fetchCms(tab) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminCmsApi[tab].list()
      cmsItems.value = Array.isArray(data) ? data : data.results || []
      return cmsItems.value
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل بيانات المحتوى.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveCms(tab, id, payload) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminCmsApi[tab].update(id, payload)
      else await adminCmsApi[tab].create(payload)
      await fetchCms(tab)
    } catch (err) {
      error.value = err.userMessage || 'تعذر حفظ العنصر.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function removeCms(tab, id) {
    await adminCmsApi[tab].remove(id)
    await fetchCms(tab)
  }

  async function fetchServices(tab) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminServicesApi[tab].list()
      const list = Array.isArray(data) ? data : data.results || []
      if (tab === 'b2bQuotes') b2bQuotes.value = list
      else if (tab === 'tradeInQuotes') tradeInQuotes.value = list
      else repairTickets.value = list
      return list
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل بيانات الخدمات.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function updateService(tab, id, payload) {
    saving.value = true
    error.value = ''
    try {
      await adminServicesApi[tab].update(id, payload)
      await fetchServices(tab)
    } catch (err) {
      error.value = err.userMessage || 'تعذر التحديث.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function fetchNotifications(tab) {
    loading.value = true
    error.value = ''
    try {
      const { data } = await adminNotificationsApi[tab].list()
      const list = Array.isArray(data) ? data : data.results || []
      if (tab === 'templates') templates.value = list
      else notificationLogs.value = list
      return list
    } finally {
      loading.value = false
    }
  }

  async function updateTemplate(id, payload) {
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
    coupons,
    customers,
    reviews,
    subscribers,
    cmsItems,
    b2bQuotes,
    tradeInQuotes,
    repairTickets,
    templates,
    notificationLogs,
    fetchMarketing,
    saveMarketing,
    removeMarketing,
    fetchCms,
    saveCms,
    removeCms,
    fetchServices,
    updateService,
    fetchNotifications,
    updateTemplate,
  }
})
