import { ref } from 'vue'
import { defineStore } from 'pinia'
import { adminOrdersApi } from '@/api/admin'

export const useAdminOrdersStore = defineStore('adminOrders', () => {
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')

  const orders = ref([])
  const proofs = ref([])
  const paymentMethods = ref([])
  const zones = ref([])

  const filters = ref({
    search: '',
    status: null,
  })

  async function fetchOrders() {
    loading.value = true
    error.value = ''
    try {
      const params = {}
      if (filters.value.search) params.search = filters.value.search
      if (filters.value.status) params.status = filters.value.status
      const { data } = await adminOrdersApi.orders.list(params)
      orders.value = Array.isArray(data) ? data : data.results || []
      return orders.value
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل الطلبات.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function fetchResource(tab) {
    if (tab === 'orders') return fetchOrders()
    loading.value = true
    error.value = ''
    try {
      const keyMap = { proofs: 'paymentProofs', paymentMethods: 'paymentMethods', zones: 'zones' }
      const { data } = await adminOrdersApi[keyMap[tab]].list()
      const list = Array.isArray(data) ? data : data.results || []
      if (tab === 'proofs') proofs.value = list
      else if (tab === 'paymentMethods') paymentMethods.value = list
      else zones.value = list
      return list
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل البيانات.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function transitionOrder(orderId, payload) {
    saving.value = true
    error.value = ''
    try {
      const { data } = await adminOrdersApi.orders.transition(orderId, payload)
      await fetchOrders()
      return data
    } catch (err) {
      error.value = err.userMessage || 'تعذر تغيير حالة الطلب.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function updatePaymentStatus(orderId, paymentStatus) {
    const { data } = await adminOrdersApi.orders.updatePaymentStatus(orderId, paymentStatus)
    await fetchOrders()
    return data
  }

  async function reviewProof(proofId, statusVal) {
    await adminOrdersApi.paymentProofs.review(proofId, statusVal)
    await fetchResource('proofs')
  }

  async function saveSimple(resource, id, payload) {
    saving.value = true
    try {
      if (id) await adminOrdersApi[resource].update(id, payload)
      else await adminOrdersApi[resource].create(payload)
      await fetchResource(resource)
    } finally {
      saving.value = false
    }
  }

  async function deleteSimple(resource, id) {
    await adminOrdersApi[resource].remove(id)
    await fetchResource(resource)
  }

  return {
    loading,
    saving,
    error,
    orders,
    proofs,
    paymentMethods,
    zones,
    filters,
    fetchOrders,
    fetchResource,
    transitionOrder,
    updatePaymentStatus,
    reviewProof,
    saveSimple,
    deleteSimple,
  }
})
