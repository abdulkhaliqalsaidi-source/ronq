import { describe, it, expect, beforeEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useCheckoutStore } from '../checkout'
import { useCartStore } from '../cart'
import { useCatalogStore } from '../catalog'

describe('useCheckoutStore', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('calculates delivery fee and total correctly based on selected zone', () => {
    const cartStore = useCartStore()
    const catalogStore = useCatalogStore()
    const checkoutStore = useCheckoutStore()

    // Mock catalog zones (Saudi zones)
    catalogStore.zones = [
      { id: 1, name: 'الرياض والدرعية', delivery_fee: '25.00' },
      { id: 2, name: 'جدة ومكة المكرمة', delivery_fee: '35.00' },
    ]

    // Add item to cart: 2 * 200 = 400
    cartStore.addItem({ id: 10, name: 'كتاب تقني', price: '200.00' }, 2)
    expect(cartStore.subtotal).toBe(400)

    // No zone selected yet
    expect(checkoutStore.deliveryFee).toBe(0)
    expect(checkoutStore.estimatedTotal).toBe(400)

    // Select Zone 1
    checkoutStore.form.zone_id = 1
    expect(checkoutStore.deliveryFee).toBe(25)
    expect(checkoutStore.estimatedTotal).toBe(425)

    // Switch to Zone 2
    checkoutStore.form.zone_id = 2
    expect(checkoutStore.deliveryFee).toBe(35)
    expect(checkoutStore.estimatedTotal).toBe(435)
  })

  it('detects wallet vs cod payment method', () => {
    const catalogStore = useCatalogStore()
    const checkoutStore = useCheckoutStore()

    catalogStore.paymentMethods = [
      { id: 1, name: 'الدفع عند الاستلام', type: 'cod' },
      { id: 2, name: 'STC Pay', type: 'wallet', account_number: '0501112233' },
    ]

    checkoutStore.form.payment_method_id = 1
    expect(checkoutStore.isWalletPayment).toBe(false)

    checkoutStore.form.payment_method_id = 2
    expect(checkoutStore.isWalletPayment).toBe(true)
  })

  it('generates WhatsApp confirmation link with complete order details (Spec §7)', () => {
    const catalogStore = useCatalogStore()
    const checkoutStore = useCheckoutStore()

    catalogStore.storeSettings = {
      store_name: 'مكتبة جرير',
      whatsapp_number: '966920000089',
      currency: 'SAR',
    }

    const mockOrder = {
      number: 'JR-20261119-001',
      customer_name: 'عبدالرحمن الشهري',
      phone: '+966501234567',
      zone_name: 'الرياض والدرعية',
      country_code: 'SA',
      city: 'الرياض',
      region: 'منطقة الرياض',
      postal_code: '12345',
      address_text: 'طريق الملك فهد، حي المروج',
      landmark: 'بجانب معرض جرير',
      payment_method_name: 'الدفع عند الاستلام',
      items: [
        { product_name: 'آيباد أبل برو 11 بوصة M4', quantity: 1, unit_price: '4199.00' },
      ],
      subtotal: '4199.00',
      delivery_fee: '25.00',
      total: '4224.00',
    }

    const waLink = checkoutStore.buildWhatsAppLink(mockOrder)
    expect(waLink).toBeTruthy()
    expect(waLink).toContain('https://wa.me/966920000089?text=')

    const decoded = decodeURIComponent(waLink)
    expect(decoded).toContain('JR-20261119-001')
    expect(decoded).toContain('عبدالرحمن الشهري')
    expect(decoded).toContain('+966501234567')
    expect(decoded).toContain('الرياض والدرعية')
    expect(decoded).toContain('آيباد أبل برو 11 بوصة M4 × 1')
    expect(decoded).toContain('4,224.00')
    expect(decoded).toContain('ر.س')
  })

  it('resets form properly', () => {
    const checkoutStore = useCheckoutStore()
    checkoutStore.form.customer_name = 'سلطان'
    checkoutStore.form.phone = '+966551112233'
    checkoutStore.form.zone_id = 1

    checkoutStore.resetForm()
    expect(checkoutStore.form.customer_name).toBe('')
    expect(checkoutStore.form.phone).toBe('')
    expect(checkoutStore.form.zone_id).toBeNull()
  })

  it('calculates 0% VAT and detects Yemen country code', () => {
    const checkoutStore = useCheckoutStore()
    checkoutStore.form.country_code = 'YE'
    expect(checkoutStore.isYemen).toBe(true)
    expect(checkoutStore.vatRate).toBe(0)

    checkoutStore.form.country_code = 'SA'
    expect(checkoutStore.isYemen).toBe(false)
    expect(checkoutStore.vatRate).toBe(0.15)
  })
})
