import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

const STORAGE_KEY = 'jarir_wishlist_v1'

function readSavedItems() {
  try {
    const value = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]')
    return Array.isArray(value) ? value.filter((item) => Number.isInteger(item?.id)) : []
  } catch {
    return []
  }
}

export const useWishlistStore = defineStore('wishlist', () => {
  const items = ref(readSavedItems())
  const count = computed(() => items.value.length)

  function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items.value))
  }

  function has(productId) {
    return items.value.some((item) => item.id === productId)
  }

  function toggle(product) {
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

  function remove(productId) {
    items.value = items.value.filter((item) => item.id !== productId)
    persist()
  }

  return { items, count, has, toggle, remove }
})
