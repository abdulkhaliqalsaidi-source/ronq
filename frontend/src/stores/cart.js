/**
 * cart.js — Pinia store for shopping cart
 *
 * Cart lives in localStorage (Spec §6: "السلة في الواجهة").
 * Server never sees prices — only product_id + quantity.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const STORAGE_KEY = 'jarir_cart_v2'
const COUPON_KEY = 'jarir_cart_coupon'

function loadFromStorage() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter(
      (item) => item && Number.isInteger(item.product?.id) && typeof item.product.price !== 'undefined' && item.quantity > 0
    )
  } catch {
    return []
  }
}

function loadCouponFromStorage() {
  try {
    const raw = localStorage.getItem(COUPON_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export const useCartStore = defineStore('cart', () => {
  // items: [{ product: {...}, quantity: number }]
  const items = ref(loadFromStorage())
  const appliedCoupon = ref(loadCouponFromStorage())

  function persist() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(items.value))
  }

  function persistCoupon() {
    if (appliedCoupon.value) {
      localStorage.setItem(COUPON_KEY, JSON.stringify(appliedCoupon.value))
    } else {
      localStorage.removeItem(COUPON_KEY)
    }
  }

  // Computed
  const totalItems = computed(() =>
    items.value.reduce((sum, item) => sum + item.quantity, 0)
  )

  const subtotal = computed(() =>
    items.value.reduce(
      (sum, item) => sum + Number(item.product.price) * item.quantity,
      0
    )
  )

  const discountAmount = computed(() => {
    if (!appliedCoupon.value) return 0
    return Number(appliedCoupon.value.discount_amount || 0)
  })

  const totalAfterDiscount = computed(() => {
    return Math.max(0, subtotal.value - discountAmount.value)
  })

  const isEmpty = computed(() => items.value.length === 0)

  // Actions
  function addItem(product, quantity = 1) {
    const existing = items.value.find((i) => i.product.id === product.id)
    if (existing) {
      existing.quantity += quantity
    } else {
      items.value.push({ product, quantity })
    }
    persist()
  }

  function removeItem(productId) {
    items.value = items.value.filter((i) => i.product.id !== productId)
    persist()
    if (isEmpty.value) {
      removeCoupon()
    }
  }

  function updateQuantity(productId, quantity) {
    const item = items.value.find((i) => i.product.id === productId)
    if (item) {
      if (quantity <= 0) {
        removeItem(productId)
      } else {
        item.quantity = quantity
        persist()
      }
    }
  }

  function applyCoupon(couponData) {
    appliedCoupon.value = couponData
    persistCoupon()
  }

  function removeCoupon() {
    appliedCoupon.value = null
    persistCoupon()
  }

  function clearCart() {
    items.value = []
    appliedCoupon.value = null
    localStorage.removeItem(STORAGE_KEY)
    localStorage.removeItem(COUPON_KEY)
  }

  /**
   * Returns the payload for POST /api/v1/orders/
   * Note: prices are NOT included — server computes them (Spec §5 rule 2)
   */
  function getOrderItems() {
    return items.value.map((item) => ({
      product_id: item.product.id,
      quantity: item.quantity,
    }))
  }

  return {
    items,
    appliedCoupon,
    totalItems,
    subtotal,
    discountAmount,
    totalAfterDiscount,
    isEmpty,
    addItem,
    removeItem,
    updateQuantity,
    applyCoupon,
    removeCoupon,
    clearCart,
    getOrderItems,
  }
})
