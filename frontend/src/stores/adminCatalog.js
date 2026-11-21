import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { adminCatalogApi } from '@/api/admin'

export const useAdminCatalogStore = defineStore('adminCatalog', () => {
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')

  const products = ref([])
  const categories = ref([])
  const brands = ref([])

  const filters = ref({
    search: '',
    category: null,
    lowStock: false,
  })

  const categoryOptions = computed(() =>
    categories.value.map((c) => ({ title: c.name, value: c.id }))
  )
  const brandOptions = computed(() =>
    brands.value.map((b) => ({ title: b.name, value: b.id }))
  )

  async function fetchMeta() {
    const [catsRes, brandsRes] = await Promise.all([
      adminCatalogApi.categories.list({ page_size: 200 }),
      adminCatalogApi.brands.list({ page_size: 200 }),
    ])
    categories.value = Array.isArray(catsRes.data) ? catsRes.data : catsRes.data.results || []
    brands.value = Array.isArray(brandsRes.data) ? brandsRes.data : brandsRes.data.results || []
  }

  async function fetchProducts() {
    loading.value = true
    error.value = ''
    try {
      const params = {}
      if (filters.value.search) params.search = filters.value.search
      if (filters.value.category) params.category = filters.value.category
      if (filters.value.lowStock) params.low_stock = 1
      const { data } = await adminCatalogApi.products.list(params)
      products.value = Array.isArray(data) ? data : data.results || []
      return products.value
    } catch (err) {
      error.value = err.userMessage || 'تعذر تحميل المنتجات.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveProduct(id, payload) {
    saving.value = true
    error.value = ''
    try {
      const res = id
        ? await adminCatalogApi.products.update(id, payload)
        : await adminCatalogApi.products.create(payload)
      await fetchProducts()
      return res.data
    } catch (err) {
      error.value = err.userMessage || 'تعذر حفظ المنتج.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function uploadProductImage(productId, file, sortOrder = 1) {
    const fd = new FormData()
    fd.append('product', String(productId))
    fd.append('image', file)
    fd.append('sort_order', String(sortOrder))
    const { data } = await adminCatalogApi.productImages.create(fd)
    await fetchProducts()
    return data
  }

  async function removeProductImage(imageId) {
    await adminCatalogApi.productImages.remove(imageId)
    await fetchProducts()
  }

  async function addProductVariant(payload) {
    const { data } = await adminCatalogApi.productVariants.create(payload)
    await fetchProducts()
    return data
  }

  async function removeProductVariant(variantId) {
    await adminCatalogApi.productVariants.remove(variantId)
    await fetchProducts()
  }

  async function saveSimple(resource, id, formData) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminCatalogApi[resource].update(id, formData)
      else await adminCatalogApi[resource].create(formData)
      await fetchMeta()
    } catch (err) {
      error.value = err.userMessage || 'تعذر الحفظ.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function deleteRecord(resource, id) {
    error.value = ''
    try {
      await adminCatalogApi[resource].remove(id)
      if (resource === 'products') await fetchProducts()
      else await fetchMeta()
    } catch (err) {
      error.value = err.userMessage || 'تعذر الحذف.'
      throw err
    }
  }

  return {
    loading,
    saving,
    error,
    products,
    categories,
    brands,
    filters,
    categoryOptions,
    brandOptions,
    fetchMeta,
    fetchProducts,
    saveProduct,
    uploadProductImage,
    removeProductImage,
    addProductVariant,
    removeProductVariant,
    saveSimple,
    deleteRecord,
  }
})
