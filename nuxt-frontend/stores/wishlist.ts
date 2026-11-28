import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import type { Product } from '~/types/catalog'

const STORAGE_KEY = 'jarir_wishlist_v1'

export const useWishlistStore = defineStore('wishlist', () => {
  const items = ref<Product[]>([])
  const hydrated = shallowRef(false)
  const count = computed(() => items.value.length)

  function hydrate() {
    if (!import.meta.client || hydrated.value) return
    hydrated.value = true
    try {
      const value = JSON.parse(window.localStorage.getItem(STORAGE_KEY) || '[]')
      items.value = Array.isArray(value) ? value.filter((item) => Number.isInteger(item?.id)) : []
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
    return items.value.some((item) => item.id === productId)
  }

  function toggle(product: Product): boolean {
    if (!hydrated.value && import.meta.client) hydrate()
    if (!Number.isInteger(product?.id)) return false
    if (has(product.id)) {
      items.value = items.value.filter((item) => item.id !== product.id)
      persist()
      return false
    }
    items.value = [...items.value, product]
    persist()
    return true
  }

  function remove(productId: number) {
    items.value = items.value.filter((item) => item.id !== productId)
    persist()
  }

  return { items, hydrated, count, hydrate, has, toggle, remove }
})
