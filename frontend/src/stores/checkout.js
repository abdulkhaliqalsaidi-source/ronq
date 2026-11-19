/**
 * checkout.js — Pinia store for the checkout process
 * Manages form state, order submission, and WhatsApp confirmation link.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { ordersApi } from '@/api'
import { useCartStore } from './cart'
import { useCatalogStore } from './catalog'
import { formatCurrency } from '@/utils/currency'

export const useCheckoutStore = defineStore('checkout', () => {
  const cartStore = useCartStore()
  const catalogStore = useCatalogStore()

  // Form fields
  const form = ref({
    customer_name: '',
    phone: '',
    country_code: 'SA',
    city: '',
    region: '',
    postal_code: '',
    zone_id: null,
    address_text: '',
    landmark: '',
    fulfillment_type: 'delivery', // 'delivery' or 'pickup'
    pickup_branch_id: null,
    payment_method_id: null,
    notes: '',
    location_lat: null,
    location_lng: null,
    // Wallet proof fields (local only — submitted separately)
    reference_number: '',
    receipt_image: null,
  })

  const submitting = ref(false)
  const error = ref(null)
  const completedOrder = ref(null)

  // Computed delivery fee based on selected zone & fulfillment type
  const selectedZone = computed(() =>
    catalogStore.zones.find((z) => z.id === form.value.zone_id) || null
  )

  const deliveryFee = computed(() => {
    if (form.value.fulfillment_type === 'pickup') return 0
    return selectedZone.value ? Number(selectedZone.value.delivery_fee) : 0
  })

  const estimatedTotal = computed(() =>
    Math.max(0, cartStore.totalAfterDiscount + deliveryFee.value)
  )

  const selectedPaymentMethod = computed(() =>
    catalogStore.paymentMethods.find((m) => m.id === form.value.payment_method_id) || null
  )

  const isWalletPayment = computed(() =>
    selectedPaymentMethod.value?.type === 'wallet'
  )

  const isYemen = computed(() => form.value.country_code === 'YE')

  const vatRate = computed(() => {
    return form.value.country_code === 'YE' ? 0.00 : 0.15
  })

  /**
   * Submit order to POST /api/v1/orders/
   * Items come from cartStore (product_id + quantity only — no prices).
   */
  async function submitOrder() {
    submitting.value = true
    error.value = null

    try {
      const payload = {
        customer_name: form.value.customer_name,
        phone: form.value.phone,
        country_code: form.value.country_code,
        city: form.value.city,
        region: form.value.region,
        postal_code: form.value.postal_code,
        zone_id: form.value.zone_id,
        address_text: form.value.address_text || (form.value.fulfillment_type === 'pickup' ? 'استلام من المعرض' : ''),
        landmark: form.value.landmark,
        fulfillment_type: form.value.fulfillment_type,
        pickup_branch_id: form.value.pickup_branch_id,
        coupon_code: cartStore.appliedCoupon?.code || '',
        payment_method_id: form.value.payment_method_id,
        notes: form.value.notes,
        location_lat: form.value.location_lat,
        location_lng: form.value.location_lng,
        items: cartStore.getOrderItems(),
      }

      const { data } = await ordersApi.createOrder(payload)
      completedOrder.value = data

      // Upload payment proof if wallet payment
      if (isWalletPayment.value && (form.value.reference_number || form.value.receipt_image)) {
        await uploadProof(data.number)
      }

      cartStore.clearCart()
      return data
    } catch (e) {
      error.value = e.userMessage || 'فشل في إرسال الطلب'
      return null
    } finally {
      submitting.value = false
    }
  }

  async function uploadProof(orderNumber) {
    const fd = new FormData()
    if (form.value.phone) {
      fd.append('phone', form.value.phone)
    }
    if (form.value.reference_number) {
      fd.append('reference_number', form.value.reference_number)
    }
    if (form.value.receipt_image) {
      const file = Array.isArray(form.value.receipt_image) ? form.value.receipt_image[0] : form.value.receipt_image
      if (file) {
        fd.append('receipt_image', file)
      }
    }
    try {
      await ordersApi.uploadPaymentProof(orderNumber, fd)
    } catch (e) {
      // Non-blocking: proof upload failure shouldn't block order success
      console.warn('Payment proof upload failed:', e)
    }
  }

  /**
   * Generate WhatsApp confirmation link (Spec §7)
   * Opens wa.me with a pre-filled message summarizing the order.
   */
  function buildWhatsAppLink(order) {
    const storePhone = catalogStore.storeSettings?.whatsapp_number || ''
    if (!storePhone || !order) return null

    const currency = order.currency_code || catalogStore.storeSettings?.currency || 'SAR'
    const lines = [
      `✅ طلب جديد رقم: ${order.number}`,
      `👤 الاسم: ${order.customer_name}`,
      `📱 الهاتف: ${order.phone}`,
      `📍 المنطقة: ${order.zone_name}`,
      `🌍 الدولة: ${order.country_code}`,
      `🏙️ المدينة: ${order.city}${order.region ? `، ${order.region}` : ''}${order.postal_code ? `، ${order.postal_code}` : ''}`,
      `🏠 العنوان: ${order.address_text}`,
      order.landmark ? `🔖 أقرب معلم: ${order.landmark}` : '',
      `💳 طريقة الدفع: ${order.payment_method_name}`,
      ``,
      `📦 المنتجات:`,
      ...order.items.map(
        (item) => `  • ${item.product_name} × ${item.quantity} = ${formatCurrency(Number(item.unit_price) * item.quantity, currency)}`
      ),
      ``,
      `💰 المجموع: ${formatCurrency(order.subtotal, currency)}`,
      `🚚 التوصيل: ${formatCurrency(order.delivery_fee, currency)}`,
      `💵 الإجمالي: ${formatCurrency(order.total, currency)}`,
    ].filter(Boolean).join('\n')

    return `https://wa.me/${storePhone}?text=${encodeURIComponent(lines)}`
  }

  function resetForm() {
    form.value = {
      customer_name: '',
      phone: '',
      country_code: 'SA',
      city: '',
      region: '',
      postal_code: '',
      zone_id: null,
      address_text: '',
      landmark: '',
      fulfillment_type: 'delivery',
      pickup_branch_id: null,
      payment_method_id: null,
      notes: '',
      location_lat: null,
      location_lng: null,
      reference_number: '',
      receipt_image: null,
    }
    completedOrder.value = null
    error.value = null
  }

  return {
    form,
    submitting,
    error,
    completedOrder,
    selectedZone,
    deliveryFee,
    estimatedTotal,
    selectedPaymentMethod,
    isWalletPayment,
    isYemen,
    vatRate,
    submitOrder,
    buildWhatsAppLink,
    resetForm,
  }
})
