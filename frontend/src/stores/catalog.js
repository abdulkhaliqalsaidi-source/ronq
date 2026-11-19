/**
 * catalog.js — Pinia store for categories, products, store settings
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { catalogApi, storeApi, deliveryApi, paymentsApi } from '@/api'

export const useCatalogStore = defineStore('catalog', () => {
  const storeSettings = ref(null)
  const categories = ref([])
  const categoryTree = ref([])
  const products = ref([])
  const currentProduct = ref(null)
  const heroBanners = ref([])
  const brands = ref([])
  const collections = ref([])
  const branches = ref([])
  const zones = ref([])
  const paymentMethods = ref([])

  const loading = ref(false)
  const error = ref(null)

  async function fetchStoreSettings(force = false) {
    if (storeSettings.value && !force) return storeSettings.value
    try {
      const { data } = await storeApi.getSettings()
      storeSettings.value = data
      return storeSettings.value
    } catch (e) {
      console.error('Failed to fetch store settings:', e)
    }
  }

  async function fetchCategories(force = false) {
    if (categories.value.length && !force) return categories.value
    try {
      const { data } = await catalogApi.getCategories()
      categories.value = data.results ?? data
      return categories.value
    } catch (e) {
      error.value = e.userMessage
      return []
    }
  }

  async function fetchCategoryTree(force = false) {
    if (categoryTree.value.length && !force) return categoryTree.value
    try {
      const { data } = await catalogApi.getCategoryTree()
      categoryTree.value = data.results ?? data
      return categoryTree.value
    } catch (e) {
      error.value = e.userMessage
      return []
    }
  }

  async function fetchHeroBanners(force = false) {
    if (heroBanners.value.length && !force) return heroBanners.value
    try {
      const { data } = await storeApi.getHeroBanners()
      heroBanners.value = data.results ?? data
      return heroBanners.value
    } catch (e) {
      console.error('Failed to fetch hero banners:', e)
      return []
    }
  }

  async function fetchBrands(params = {}, force = false) {
    if (brands.value.length && Object.keys(params).length === 0 && !force) return brands.value
    try {
      const { data } = await catalogApi.getBrands(params)
      brands.value = data.results ?? data
      return brands.value
    } catch (e) {
      console.error('Failed to fetch brands:', e)
      return []
    }
  }

  async function fetchCollections(force = false) {
    if (collections.value.length && !force) return collections.value
    try {
      const { data } = await catalogApi.getCollections()
      collections.value = data.results ?? data
      return collections.value
    } catch (e) {
      console.error('Failed to fetch collections:', e)
      return []
    }
  }

  async function fetchBranches(force = false) {
    if (branches.value.length && !force) return branches.value
    try {
      const { data } = await storeApi.getBranches()
      branches.value = data.results ?? data
      return branches.value
    } catch (e) {
      console.error('Failed to fetch store branches:', e)
      return []
    }
  }

  async function fetchProducts(params = {}) {
    loading.value = true
    error.value = null
    try {
      const { data } = await catalogApi.getProducts(params)
      products.value = data.results ?? data
      return data
    } catch (e) {
      error.value = e.userMessage
      return { results: [], count: 0 }
    } finally {
      loading.value = false
    }
  }

  async function fetchProduct(slug) {
    loading.value = true
    error.value = null
    currentProduct.value = null
    try {
      const { data } = await catalogApi.getProduct(slug)
      currentProduct.value = data
    } catch (e) {
      error.value = e.userMessage
    } finally {
      loading.value = false
    }
  }

  async function fetchZones(force = false) {
    if (zones.value.length && !force) return zones.value
    try {
      const { data } = await deliveryApi.getZones()
      zones.value = data.results ?? data
      return zones.value
    } catch (e) {
      error.value = e.userMessage
      return []
    }
  }

  async function fetchPaymentMethods(force = false) {
    if (paymentMethods.value.length && !force) return paymentMethods.value
    try {
      const { data } = await paymentsApi.getMethods()
      paymentMethods.value = data.results ?? data
      return paymentMethods.value
    } catch (e) {
      error.value = e.userMessage
      return []
    }
  }

  return {
    storeSettings,
    categories,
    categoryTree,
    products,
    currentProduct,
    heroBanners,
    brands,
    collections,
    branches,
    zones,
    paymentMethods,
    loading,
    error,
    fetchStoreSettings,
    fetchCategories,
    fetchCategoryTree,
    fetchHeroBanners,
    fetchBrands,
    fetchCollections,
    fetchBranches,
    fetchProducts,
    fetchProduct,
    fetchZones,
    fetchPaymentMethods,
  }
})
