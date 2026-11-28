import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import type { AffiliateSummary, Product } from '~/types/catalog'

const STORAGE_KEY = 'jarir_compare'

export interface CompareProductItem {
  id: number
  name: string
  slug: string
  price?: number | string | null
  compare_at_price?: number | string | null
  primary_image?: string | null
  brand_name?: string
  category_name?: string
  is_in_stock?: boolean
  rating_cache?: number
  reviews_count_cache?: number
  affiliate_summary?: AffiliateSummary | null
  attributes?: Record<string, unknown>
}

export const useCompareStore = defineStore('compare', () => {
  const items = ref<CompareProductItem[]>([])
  const hydrated = shallowRef(false)

  const count = computed(() => items.value.length)
  const isFull = computed(() => items.value.length >= 4)

  function hydrate() {
    if (!import.meta.client || hydrated.value) return
    hydrated.value = true
    try {
      const parsed = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '[]')
      if (Array.isArray(parsed)) {
        items.value = parsed.filter((p) => Number.isInteger(p?.id))
      }
    } catch {
      items.value = []
    }
  }

  function persist() {
    if (!import.meta.client) return
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(items.value))
    } catch {
      // Ignore storage quota errors
    }
  }

  function has(productId: number): boolean {
    return items.value.some((p) => p.id === productId)
  }

  function add(product: Product | CompareProductItem): boolean {
    if (!hydrated.value && import.meta.client) hydrate()
    if (has(product.id)) return false
    if (items.value.length >= 4) return false

    const raw = product as Record<string, unknown>
    const brandObj = raw.brand as { name?: string } | null | undefined
    const categoryObj = raw.category as { name?: string } | null | undefined
    const images = raw.images as Array<{ image?: string }> | undefined
    const stockQty = Number(raw.stock_quantity || 0)

    items.value.push({
      id: product.id,
      name: product.name,
      slug: product.slug,
      price: (raw.price as number | string | null | undefined) ?? null,
      compare_at_price: (raw.compare_at_price as number | string | null | undefined) ?? null,
      primary_image: (product.primary_image as string | null) || images?.[0]?.image || '',
      brand_name: (product.brand_name as string) || brandObj?.name || '',
      category_name: (product.category_name as string) || categoryObj?.name || '',
      is_in_stock: (raw.is_in_stock as boolean | undefined) ?? stockQty > 0,
      rating_cache: Number(raw.rating_cache || product.rating_average || 0),
      reviews_count_cache: Number(raw.reviews_count_cache || product.rating_count || 0),
      affiliate_summary: product.affiliate_summary || null,
      attributes: (product.attributes as Record<string, unknown>) || {},
    })
    persist()
    return true
  }

  function remove(productId: number) {
    items.value = items.value.filter((p) => p.id !== productId)
    persist()
  }

  function toggle(product: Product | CompareProductItem): boolean {
    if (has(product.id)) {
      remove(product.id)
      return false
    }
    return add(product)
  }

  function clear() {
    items.value = []
    persist()
  }

  return {
    items,
    hydrated,
    count,
    isFull,
    hydrate,
    has,
    add,
    remove,
    toggle,
    clear,
  }
})
