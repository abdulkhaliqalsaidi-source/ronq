import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { adminCatalogApi } from '~/composables/useAdminApi'
import type { Brand, Category, Product } from '~/types/catalog'

type SimpleResource = 'categories' | 'brands'

export const useAdminCatalogStore = defineStore('adminCatalog', () => {
  const loading = ref(false)
  const saving = ref(false)
  const error = ref('')

  const products = ref<Product[]>([])
  const categories = ref<Category[]>([])
  const brands = ref<Brand[]>([])

  const filters = ref<{ search: string; category: number | null }>({
    search: '',
    category: null,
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
    const catsRaw = catsRes.data as { results?: Category[] } | Category[]
    const brandsRaw = brandsRes.data as { results?: Brand[] } | Brand[]
    categories.value = Array.isArray(catsRaw) ? catsRaw : catsRaw.results || []
    brands.value = Array.isArray(brandsRaw) ? brandsRaw : brandsRaw.results || []
  }

  async function fetchProducts() {
    loading.value = true
    error.value = ''
    try {
      const params: Record<string, unknown> = {}
      if (filters.value.search) params.search = filters.value.search
      if (filters.value.category) params.category = filters.value.category
      const { data } = await adminCatalogApi.products.list(params)
      const raw = data as { results?: Product[] } | Product[]
      products.value = Array.isArray(raw) ? raw : raw.results || []
      return products.value
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر تحميل المنتجات.'
      throw err
    } finally {
      loading.value = false
    }
  }

  async function saveProduct(id: number | null | undefined, payload: Record<string, unknown>) {
    saving.value = true
    error.value = ''
    try {
      const res = id
        ? await adminCatalogApi.products.update(id, payload)
        : await adminCatalogApi.products.create(payload)
      await fetchProducts()
      return res.data as unknown as Product
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر حفظ المنتج.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function uploadProductImage(productId: number, file: File, sortOrder = 1) {
    const fd = new FormData()
    fd.append('product', String(productId))
    fd.append('image', file)
    fd.append('sort_order', String(sortOrder))
    const { data } = await adminCatalogApi.productImages.create(fd)
    await fetchProducts()
    return data
  }

  async function removeProductImage(imageId: number) {
    await adminCatalogApi.productImages.remove(imageId)
    await fetchProducts()
  }

  async function addProductVariant(payload: Record<string, unknown>) {
    const { data } = await adminCatalogApi.productVariants.create(payload)
    await fetchProducts()
    return data
  }

  async function removeProductVariant(variantId: number) {
    await adminCatalogApi.productVariants.remove(variantId)
    await fetchProducts()
  }

  async function saveSimple(resource: SimpleResource, id: number | null | undefined, formData: FormData) {
    saving.value = true
    error.value = ''
    try {
      if (id) await adminCatalogApi[resource].update(id, formData)
      else await adminCatalogApi[resource].create(formData)
      await fetchMeta()
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر الحفظ.'
      throw err
    } finally {
      saving.value = false
    }
  }

  async function deleteRecord(resource: 'products' | SimpleResource, id: number) {
    error.value = ''
    try {
      await adminCatalogApi[resource].remove(id)
      if (resource === 'products') await fetchProducts()
      else await fetchMeta()
    } catch (err) {
      error.value = (err as { userMessage?: string }).userMessage || 'تعذر الحذف.'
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
