import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useCompareStore = defineStore('compare', () => {
  const items = ref(JSON.parse(localStorage.getItem('jarir_compare') || '[]'))

  const count = computed(() => items.value.length)
  const isFull = computed(() => items.value.length >= 4)

  function persist() {
    localStorage.setItem('jarir_compare', JSON.stringify(items.value))
  }

  function has(productId) {
    return items.value.some((p) => p.id === productId)
  }

  function add(product) {
    if (has(product.id)) return false
    if (items.value.length >= 4) {
      return false
    }
    items.value.push({
      id: product.id,
      name: product.name,
      slug: product.slug,
      price: product.price,
      compare_at_price: product.compare_at_price,
      primary_image: product.primary_image || product.images?.[0]?.image || '',
      brand_name: product.brand_name || product.brand?.name || '',
      category_name: product.category_name || product.category?.name || '',
      is_in_stock: product.is_in_stock ?? (product.stock_quantity > 0),
      rating_cache: product.rating_cache || 0,
      reviews_count_cache: product.reviews_count_cache || 0,
      attributes: product.attributes || {},
    })
    persist()
    return true
  }

  function remove(productId) {
    items.value = items.value.filter((p) => p.id !== productId)
    persist()
  }

  function toggle(product) {
    if (has(product.id)) {
      remove(product.id)
      return false
    } else {
      return add(product)
    }
  }

  function clear() {
    items.value = []
    persist()
  }

  return {
    items,
    count,
    isFull,
    has,
    add,
    remove,
    toggle,
    clear,
  }
})
