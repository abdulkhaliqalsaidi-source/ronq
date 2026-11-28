import { onBeforeUnmount, ref, shallowRef, watch, type Ref } from 'vue'
import type { Product } from '~/types/catalog'
import type { PaginatedResponse } from '~/types/admin'
import { catalogApi } from './useApi'

export interface UseCatalogListingArgs {
  categorySlug: Ref<string>
  collectionSlug: Ref<string>
  brandSlug: Ref<string>
  initialSearch?: string
}

export function useCatalogListing({
  categorySlug,
  collectionSlug,
  brandSlug,
  initialSearch = '',
}: UseCatalogListingArgs) {
  const products = ref<Product[]>([])
  const loading = shallowRef(false)
  const error = shallowRef('')
  const totalCount = shallowRef(0)
  const hasMore = shallowRef(false)
  const page = shallowRef(1)
  const search = shallowRef(initialSearch)
  const ordering = shallowRef('-created_at')

  let requestController: AbortController | null = null
  let debounceTimer: ReturnType<typeof setTimeout> | null = null
  let requestNumber = 0

  async function fetchPage(targetPage = 1, append = false) {
    if (import.meta.client) {
      requestController?.abort()
      requestController = new AbortController()
    }
    const currentRequest = ++requestNumber
    loading.value = true
    error.value = ''

    const params: Record<string, unknown> = {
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

    try {
      const { data } = await catalogApi.getProducts(params, {
        signal: requestController?.signal,
      })
      if (currentRequest !== requestNumber) return
      const paginated = data as PaginatedResponse<Product>
      const results = Array.isArray(paginated?.results) ? paginated.results : (data as Product[])
      products.value = append ? [...products.value, ...results] : results
      totalCount.value = paginated?.count ?? results.length
      hasMore.value = Boolean(paginated?.next)
      page.value = targetPage
    } catch (err) {
      const reqErr = err as { code?: string; userMessage?: string }
      if (reqErr.code !== 'ERR_CANCELED' && currentRequest === requestNumber) {
        error.value = reqErr.userMessage || 'تعذر تحميل المنتجات. حاول مرة أخرى.'
        if (!append) products.value = []
      }
    } finally {
      if (currentRequest === requestNumber) loading.value = false
    }
  }

  function loadMore() {
    if (!loading.value && hasMore.value) {
      void fetchPage(page.value + 1, true)
    }
  }

  if (import.meta.client) {
    watch(
      [categorySlug, collectionSlug, brandSlug, search, ordering],
      () => {
        if (debounceTimer) clearTimeout(debounceTimer)
        debounceTimer = setTimeout(() => {
          void fetchPage(1, false)
        }, 220)
      }
    )

    onBeforeUnmount(() => {
      if (debounceTimer) clearTimeout(debounceTimer)
      requestController?.abort()
    })
  }

  return {
    products,
    loading,
    error,
    totalCount,
    hasMore,
    page,
    search,
    ordering,
    fetchPage,
    loadMore,
    refresh: () => fetchPage(1, false),
  }
}
