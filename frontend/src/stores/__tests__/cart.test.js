import { describe, it, expect, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useCartStore } from '../cart'

describe('useCartStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  const mockProduct1 = {
    id: 1,
    name: 'آيباد أبل برو 11 بوصة M4',
    slug: 'apple-ipad-pro-11-m4',
    price: '4199.00',
    stock_quantity: 10,
  }

  const mockProduct2 = {
    id: 2,
    name: 'رواية أرض زيكولا',
    slug: 'ard-zikola',
    price: '38.00',
    stock_quantity: 5,
  }

  it('starts empty', () => {
    const store = useCartStore()
    expect(store.isEmpty).toBe(true)
    expect(store.items).toHaveLength(0)
    expect(store.totalItems).toBe(0)
    expect(store.subtotal).toBe(0)
  })

  it('adds an item to cart and updates computed values', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 2)

    expect(store.isEmpty).toBe(false)
    expect(store.items).toHaveLength(1)
    expect(store.items[0].product.id).toBe(1)
    expect(store.items[0].quantity).toBe(2)
    expect(store.totalItems).toBe(2)
    expect(store.subtotal).toBe(8398)
  })

  it('increments quantity when adding the same product again', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 1)
    store.addItem(mockProduct1, 3)

    expect(store.items).toHaveLength(1)
    expect(store.items[0].quantity).toBe(4)
    expect(store.totalItems).toBe(4)
    expect(store.subtotal).toBe(16796)
  })

  it('correctly calculates subtotal across multiple products', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 2) // 4199 * 2 = 8398
    store.addItem(mockProduct2, 1) // 38 * 1 = 38

    expect(store.items).toHaveLength(2)
    expect(store.totalItems).toBe(3)
    expect(store.subtotal).toBe(8436)
  })

  it('updates quantity of an item', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 2)
    store.updateQuantity(1, 5)

    expect(store.items[0].quantity).toBe(5)
    expect(store.totalItems).toBe(5)
  })

  it('removes item if quantity is set to 0 or negative', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 2)
    store.updateQuantity(1, 0)

    expect(store.items).toHaveLength(0)
    expect(store.isEmpty).toBe(true)
  })

  it('removes item directly', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 1)
    store.addItem(mockProduct2, 1)
    store.removeItem(1)

    expect(store.items).toHaveLength(1)
    expect(store.items[0].product.id).toBe(2)
  })

  it('clears entire cart', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 3)
    store.clearCart()

    expect(store.isEmpty).toBe(true)
    expect(store.items).toHaveLength(0)
    expect(localStorage.getItem('jarir_cart_v2')).toBeNull()
  })

  it('formats getOrderItems payload without prices (Spec §5 rule 2)', () => {
    const store = useCartStore()
    store.addItem(mockProduct1, 2)
    store.addItem(mockProduct2, 1)

    const orderItems = store.getOrderItems()
    expect(orderItems).toEqual([
      { product_id: 1, quantity: 2 },
      { product_id: 2, quantity: 1 },
    ])
    // Ensure no price field leaked to prevent client price tampering
    orderItems.forEach((item) => {
      expect(item.price).toBeUndefined()
      expect(item.unit_price).toBeUndefined()
    })
  })
})
