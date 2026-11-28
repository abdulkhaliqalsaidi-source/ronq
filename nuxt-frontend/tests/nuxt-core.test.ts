import { describe, expect, it, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { currencyCode, formatCurrency } from '../utils/currency'
import { normalizePhoneNumber, isValidPhoneNumber, westernDigits } from '../utils/phone'
import { useWishlistStore } from '../stores/wishlist'
import { useCompareStore } from '../stores/compare'

describe('Currency & Phone TypeScript utilities', () => {
  it('normalizes SAR and YER currency codes and formats prices', () => {
    expect(currencyCode('ر.س.')).toBe('SAR')
    expect(currencyCode('ر.ي')).toBe('YER')
    expect(formatCurrency(199.5, 'SAR', 'en')).toContain('199.5')
    expect(formatCurrency(null, 'SAR', 'ar')).toBe('—')
  })

  it('normalizes Arabic numerals and Saudi/Yemen phone numbers', () => {
    expect(westernDigits('٠٥٥١٢٣٤٥٦٧')).toBe('0551234567')
    expect(normalizePhoneNumber('0551234567', 'SA')).toBe('+966551234567')
    expect(isValidPhoneNumber('771234567', 'YE')).toBe(true)
    expect(isValidPhoneNumber('invalid-phone', 'SA')).toBe(false)
  })
})

describe('SSR-safe Pinia Stores', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    if (typeof window !== 'undefined') {
      window.localStorage.clear()
    }
  })

  it('toggles wishlist items without throwing during SSR or hydration', () => {
    const store = useWishlistStore()
    expect(store.count).toBe(0)
    const added = store.toggle({ id: 101, name: 'سيروم رَوْنَق', slug: 'serum-1' })
    expect(added).toBe(true)
    expect(store.count).toBe(1)
    expect(store.has(101)).toBe(true)
    store.remove(101)
    expect(store.count).toBe(0)
  })

  it('limits compare list to 4 items and keeps affiliate summary', () => {
    const compare = useCompareStore()
    for (let i = 1; i <= 5; i++) {
      compare.add({
        id: i,
        name: `Product ${i}`,
        slug: `product-${i}`,
        affiliate_summary: { best_price_sar: 50 + i },
      })
    }
    expect(compare.count).toBe(4)
    expect(compare.isFull).toBe(true)
    expect(compare.items[0].affiliate_summary?.best_price_sar).toBe(51)
  })
})
