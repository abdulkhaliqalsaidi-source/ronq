import { ref } from 'vue'
import { defineStore } from 'pinia'
import { catalogApi, storeApi } from '~/composables/useApi'
import type {
  Brand,
  Category,
  HeroBanner,
  Product,
  PromoBanner,
  StoreSettings,
} from '~/types/catalog'
import type { PaginatedResponse } from '~/types/admin'

function unwrapList<T>(data: T[] | PaginatedResponse<T>): T[] {
  return Array.isArray(data) ? data : data?.results || []
}

export const useCatalogStore = defineStore('catalog', () => {
  const storeSettings = ref<StoreSettings | null>(null)
  const categories = ref<Category[]>([])
  const categoryTree = ref<Category[]>([])
  const products = ref<Product[]>([])
  const currentProduct = ref<Product | null>(null)
  const heroBanners = ref<HeroBanner[]>([])
  const promoBanners = ref<PromoBanner[]>([])
  const brands = ref<Brand[]>([])
  const collections = ref<Array<Record<string, unknown>>>([])

  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchStoreSettings(force = false) {
    if (storeSettings.value && !force) return storeSettings.value
    try {
      const { data } = await storeApi.getSettings()
      storeSettings.value = data
      return storeSettings.value
    } catch {
      return null
    }
  }

  async function fetchCategories(force = false) {
    if (categories.value.length && !force) return categories.value
    try {
      const { data } = await catalogApi.getCategories()
      categories.value = unwrapList(data)
      return categories.value
    } catch (e) {
      error.value = (e as { userMessage?: string }).userMessage || null
      return []
    }
  }

  async function fetchCategoryTree(force = false) {
    if (categoryTree.value.length && !force) return categoryTree.value
    try {
      const { data } = await catalogApi.getCategoryTree()
      categoryTree.value = unwrapList(data)
      return categoryTree.value
    } catch (e) {
      error.value = (e as { userMessage?: string }).userMessage || null
      return []
    }
  }

  async function fetchHeroBanners(force = false) {
    if (heroBanners.value.length && !force) return heroBanners.value
    try {
      const { data } = await storeApi.getHeroBanners()
      heroBanners.value = unwrapList(data)
      return heroBanners.value
    } catch {
      return []
    }
  }

  async function fetchPromoBanners(force = false) {
    if (promoBanners.value.length && !force) return promoBanners.value
    try {
      const { data } = await storeApi.getPromoBanners()
      promoBanners.value = unwrapList(data)
      return promoBanners.value
    } catch {
      return []
    }
  }

  async function fetchBrands(params: Record<string, unknown> = {}, force = false) {
    if (brands.value.length && Object.keys(params).length === 0 && !force) return brands.value
    try {
      const { data } = await catalogApi.getBrands(params)
      brands.value = unwrapList(data)
      return brands.value
    } catch {
      return []
    }
  }

  async function fetchCollections(force = false) {
    if (collections.value.length && !force) return collections.value
    try {
      const { data } = await catalogApi.getCollections()
      collections.value = unwrapList(data)
      return collections.value
    } catch {
      return []
    }
  }

  async function fetchProducts(params: Record<string, unknown> = {}) {
    loading.value = true
    error.value = null
    try {
      const { data } = await catalogApi.getProducts(params)
      products.value = unwrapList(data)
      return data
    } catch (e) {
      error.value = (e as { userMessage?: string }).userMessage || null
      return { results: [], count: 0 }
    } finally {
      loading.value = false
    }
  }

  async function fetchProduct(slug: string) {
    loading.value = true
    error.value = null
    currentProduct.value = null
    try {
      const { data } = await catalogApi.getProduct(slug)
      currentProduct.value = data
      return data
    } catch (e) {
      error.value = (e as { userMessage?: string }).userMessage || null
      return null
    } finally {
      loading.value = false
    }
  }

  return {
    storeSettings,
    categories,
    categoryTree,
    products,
    currentProduct,
    heroBanners,
    promoBanners,
    brands,
    collections,
    loading,
    error,
    fetchStoreSettings,
    fetchCategories,
    fetchCategoryTree,
    fetchHeroBanners,
    fetchPromoBanners,
    fetchBrands,
    fetchCollections,
    fetchProducts,
    fetchProduct,
  }
})
