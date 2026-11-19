import { onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { catalogApi } from '@/api'

export function useCatalogListing({ categorySlug, collectionSlug, brandSlug, initialSearch = '' }) {
  const products = ref([])
  const loading = shallowRef(false)
  const error = shallowRef('')
  const totalCount = shallowRef(0)
  const hasMore = shallowRef(false)
  const page = shallowRef(1)
  const search = shallowRef(initialSearch)
  const minPrice = shallowRef('')
  const maxPrice = shallowRef('')
  const inStock = shallowRef(false)
  const ordering = shallowRef('-created_at')

  let requestController = null
  let debounceTimer = null
  let requestNumber = 0

  async function fetchPage(targetPage = 1, append = false) {
    requestController?.abort()
    const controller = new AbortController()
    requestController = controller
    const currentRequest = ++requestNumber
    loading.value = true
    error.value = ''

    const params = {
      page: targetPage,
      ordering: ordering.value,
    }
    const category = categorySlug.value
    const collection = collectionSlug.value
    const brand = brandSlug.value
    if (category && category !== 'all') params.category = category
    if (collection) params.collection = collection
    if (brand) params.brand = brand
    if (search.value.trim()) params.search = search.value.trim()
    if (minPrice.value !== '') params.min_price = minPrice.value
    if (maxPrice.value !== '') params.max_price = maxPrice.value
    if (inStock.value) params.in_stock = 'true'

    try {
      const { data } = await catalogApi.getProducts(params, { signal: controller.signal })
      if (currentRequest !== requestNumber) return
      const results = data.results ?? data
      products.value = append ? [...products.value, ...results] : results
      totalCount.value = data.count ?? results.length
      hasMore.value = Boolean(data.next)
      page.value = targetPage
    } catch (requestError) {
      if (requestError.code !== 'ERR_CANCELED' && currentRequest === requestNumber) {
        error.value = requestError.userMessage || 'تعذر تحميل المنتجات. حاول مرة أخرى.'
        if (!append) products.value = []
      }
    } finally {
      if (currentRequest === requestNumber) loading.value = false
    }
  }

  function loadMore() {
    if (!loading.value && hasMore.value) fetchPage(page.value + 1, true)
  }

  watch(
    [categorySlug, collectionSlug, brandSlug, search, minPrice, maxPrice, inStock, ordering],
    () => {
      window.clearTimeout(debounceTimer)
      debounceTimer = window.setTimeout(() => fetchPage(1, false), 220)
    },
    { immediate: true },
  )

  onBeforeUnmount(() => {
    window.clearTimeout(debounceTimer)
    requestController?.abort()
  })

  return {
    products,
    loading,
    error,
    totalCount,
    hasMore,
    page,
    search,
    minPrice,
    maxPrice,
    inStock,
    ordering,
    loadMore,
    refresh: () => fetchPage(1, false),
  }
}
