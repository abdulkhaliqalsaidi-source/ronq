<template>
  <div class="site-container py-6" id="cart-page">
    <div class="d-flex align-center justify-space-between mb-4">
      <h1 class="page-heading">سلة التسوق</h1>
      <span v-if="!cartStore.isEmpty" class="items-count-badge">
        ({{ cartStore.totalItems }} منتجات)
      </span>
    </div>

    <!-- Empty cart state -->
    <div v-if="cartStore.isEmpty" class="jarir-card py-12 px-6 text-center">
      <v-icon icon="mdi-cart-outline" size="64" color="#9ca3af" class="mb-4" />
      <h2 class="text-h6 font-weight-bold mb-2">سلتك فارغة</h2>
      <p class="text-grey-darken-1 mb-6">لم تضف أي منتجات إلى سلتك بعد. استكشف أحدث المنتجات والعروض الآن.</p>
      <v-btn
        color="#D4070E"
        size="large"
        class="text-white font-weight-bold px-8 jarir-btn-primary"
        to="/category/all"
        elevation="0"
      >
        تسوق الآن
      </v-btn>
    </div>

    <div v-else class="cart-layout">
      <!-- Cart items list & Free shipping progress -->
      <div class="cart-items-section">
        <!-- Free Shipping Banner -->
        <div class="free-shipping-card jarir-card pa-4 mb-4 bg-white border">
          <div class="d-flex align-center justify-space-between mb-2">
            <div class="d-flex align-center gap-2">
              <v-icon size="22" :color="isFreeShipping ? '#059669' : '#D4070E'">
                {{ isFreeShipping ? 'mdi-truck-check' : 'mdi-truck-fast-outline' }}
              </v-icon>
              <span class="text-body-2 font-weight-bold text-navy" v-if="isFreeShipping">
                تهانينا! طلبيتك مؤهلة للشحن المجاني السريع!
              </span>
              <span class="text-body-2 font-weight-bold text-navy" v-else>
                أضف بقيمة <strong>{{ formatPrice(remainingForFreeShipping) }}</strong> إضافية للحصول على شحن مجاني
              </span>
            </div>
            <span class="text-caption font-weight-black" :class="isFreeShipping ? 'text-success' : 'text-jarir-red'">
              {{ freeShippingPercent }}%
            </span>
          </div>
          <div class="shipping-track bg-grey-lighten-3 rounded-xs overflow-hidden">
            <div
              class="shipping-fill"
              :class="isFreeShipping ? 'bg-success' : 'bg-jarir-red'"
              :style="{ width: `${freeShippingPercent}%` }"
            ></div>
          </div>
        </div>

        <div class="jarir-card pa-0 overflow-hidden mb-4">
          <div class="cart-table-header px-4 py-3 bg-grey-lighten-4 border-b d-none d-sm-flex justify-space-between text-caption font-weight-bold text-grey-darken-2">
            <span>المنتج</span>
            <div class="d-flex gap-8">
              <span style="width: 100px; text-align: center;">الكمية</span>
              <span style="width: 90px; text-align: end;">السعر</span>
            </div>
          </div>

          <div
            v-for="(item, index) in cartStore.items"
            :key="item.product.id"
            class="cart-item-row px-4 py-4 d-flex align-center justify-space-between"
            :class="{ 'border-b': index < cartStore.items.length - 1 }"
          >
            <div class="d-flex align-center gap-4 flex-grow-1">
              <v-img
                :src="item.product.primary_image || '/placeholder-product.svg'"
                width="72"
                height="72"
                cover
                class="cart-product-img rounded-xs border"
                loading="lazy"
              />
              <div class="cart-product-info">
                <router-link
                  :to="`/product/${item.product.slug}`"
                  class="cart-product-title text-decoration-none"
                >
                  {{ item.product.name }}
                </router-link>
                <div class="text-caption text-grey-darken-1 mt-1">
                  {{ formatPrice(item.product.price) }} / للقطعة
                </div>
                <div v-if="item.product.warranty && item.product.warranty === 'extended'" class="text-caption text-success font-weight-bold mt-1">
                  <v-icon size="13" color="#059669">mdi-shield-check</v-icon>
                  حماية جرير بلس (+149 ر.س)
                </div>
              </div>
            </div>

            <div class="d-flex align-center gap-6 mt-3 mt-sm-0">
              <!-- Quantity Controls -->
              <div class="qty-control d-flex align-center border rounded-xs">
                <v-btn
                  icon="mdi-minus"
                  variant="text"
                  size="x-small"
                  @click="cartStore.updateQuantity(item.product.id, item.quantity - 1)"
                  :id="`decrease-${item.product.id}`"
                />
                <span class="px-3 font-weight-bold text-body-2">{{ item.quantity }}</span>
                <v-btn
                  icon="mdi-plus"
                  variant="text"
                  size="x-small"
                  @click="cartStore.updateQuantity(item.product.id, item.quantity + 1)"
                  :disabled="item.quantity >= item.product.stock_quantity"
                  :id="`increase-${item.product.id}`"
                />
              </div>

              <!-- Line Total -->
              <div class="line-total text-end" style="min-width: 90px;">
                <div class="font-weight-bold text-body-1 text-jarir-red">
                  {{ formatPrice(Number(item.product.price) * item.quantity) }}
                </div>
                <span class="vat-badge">شامل الضريبة</span>
              </div>

              <!-- Delete Button -->
              <v-btn
                icon="mdi-trash-can-outline"
                variant="text"
                color="error"
                size="small"
                @click="cartStore.removeItem(item.product.id)"
                :id="`remove-${item.product.id}`"
              />
            </div>
          </div>
        </div>

        <div class="d-flex justify-space-between align-center">
          <v-btn
            variant="text"
            color="grey-darken-2"
            size="small"
            to="/category/all"
          >
            <v-icon start icon="mdi-arrow-right" />
            متابعة التسوق
          </v-btn>

          <v-btn
            variant="text"
            color="error"
            size="small"
            @click="cartStore.clearCart()"
            id="clear-cart-btn"
          >
            <v-icon start icon="mdi-delete-sweep-outline" />
            إفراغ السلة
          </v-btn>
        </div>
      </div>

      <!-- Order summary sidebar -->
      <div class="cart-summary-section">
        <div class="jarir-card pa-5 bg-white">
          <h2 class="text-h6 font-weight-bold mb-4 border-b pb-3 text-navy">ملخص الطلب</h2>

          <!-- Coupon Input Box -->
          <div class="coupon-box mb-4">
            <div v-if="cartStore.appliedCoupon" class="applied-coupon-card pa-3 bg-green-lighten-5 border rounded-xs d-flex justify-space-between align-center">
              <div>
                <div class="d-flex align-center gap-1 text-caption font-weight-black text-success">
                  <v-icon size="16" color="#059669">mdi-tag-check</v-icon>
                  كوبون: {{ cartStore.appliedCoupon.code }}
                </div>
                <div class="text-caption text-grey-darken-2">
                  وفرت {{ formatPrice(cartStore.appliedCoupon.discount_amount) }}
                </div>
              </div>
              <v-btn
                icon="mdi-close"
                variant="text"
                size="x-small"
                color="error"
                @click="cartStore.removeCoupon()"
                title="إلغاء الكوبون"
              />
            </div>

            <div v-else class="coupon-input-group d-flex gap-2">
              <input
                v-model="couponCodeInput"
                type="text"
                placeholder="كود الخصم / الكوبون"
                class="coupon-input flex-1"
                @keyup.enter="handleApplyCoupon"
              />
              <v-btn
                color="#1A2330"
                variant="flat"
                size="small"
                class="font-weight-bold text-white px-3"
                :loading="checkingCoupon"
                :disabled="!couponCodeInput.trim()"
                @click="handleApplyCoupon"
              >
                تطبيق
              </v-btn>
            </div>
            <div v-if="couponError" class="text-caption text-error mt-1">{{ couponError }}</div>
          </div>
          
          <div class="d-flex justify-space-between mb-2">
            <span class="text-grey-darken-1">المجموع الفرعي</span>
            <span class="font-weight-bold text-navy">{{ formatPrice(cartStore.subtotal) }}</span>
          </div>

          <div v-if="cartStore.discountAmount > 0" class="d-flex justify-space-between mb-2 text-success font-weight-bold">
            <span>الخصم المطبق (كوبون)</span>
            <span>- {{ formatPrice(cartStore.discountAmount) }}</span>
          </div>

          <div class="d-flex justify-space-between mb-3 text-grey-darken-1">
            <span>الشحن والتوصيل</span>
            <span :class="isFreeShipping ? 'text-success font-weight-bold' : 'text-caption'">
              {{ isFreeShipping ? 'مجاناً' : 'يُحسب عند إتمام الطلب' }}
            </span>
          </div>

          <div class="d-flex justify-space-between mb-3 text-caption text-grey-darken-2 bg-grey-lighten-4 pa-2 rounded-xs">
            <span>ضريبة القيمة المضافة (15%)</span>
            <span>مشمولة وفق معايير هيئة الزكاة (ZATCA)</span>
          </div>

          <v-divider class="my-4" />

          <div class="d-flex justify-space-between align-center mb-4">
            <span class="font-weight-bold text-body-1 text-navy">المجموع النهائي</span>
            <div class="text-end">
              <span class="text-h5 font-weight-black text-jarir-red">{{ formatPrice(cartStore.totalAfterDiscount) }}</span>
            </div>
          </div>

          <!-- Installment Preview Tabby & Tamara -->
          <div class="installments-box pa-3 bg-grey-lighten-5 border rounded-xs mb-4">
            <div class="text-caption text-grey-darken-3 mb-1">
              قسّمها على 4 دفعات شهرية بقيمة:
            </div>
            <div class="d-flex align-center justify-space-between">
              <strong class="text-body-2 font-weight-black text-navy">
                {{ formatPrice(Math.round((cartStore.totalAfterDiscount / 4) * 100) / 100) }} / شهر
              </strong>
              <div class="d-flex gap-1 text-caption font-weight-bold text-grey">
                <span>تمارا</span> • <span>تابي</span>
              </div>
            </div>
          </div>

          <v-btn
            color="#D4070E"
            size="large"
            block
            class="jarir-btn-primary py-3 mb-3 text-white font-weight-bold"
            to="/checkout"
            id="proceed-checkout-btn"
            elevation="0"
          >
            متابعة إتمام الطلب
            <v-icon end icon="mdi-arrow-left" />
          </v-btn>

          <div class="trust-features text-caption text-grey-darken-1 pt-3 border-t">
            <div class="d-flex align-center gap-2 mb-2">
              <v-icon icon="mdi-shield-check-outline" size="18" color="#059669" />
              <span>تسوق آمن ووسائل دفع متعددة ومشفرة</span>
            </div>
            <div class="d-flex align-center gap-2">
              <v-icon icon="mdi-keyboard-return" size="18" color="#1A2330" />
              <span>إرجاع سهل وسريع خلال 3 إلى 7 أيام</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useCartStore } from '@/stores/cart'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'
import { promotionsApi } from '@/api'

const cartStore = useCartStore()
const catalogStore = useCatalogStore()

const FREE_SHIPPING_THRESHOLD = 200

const couponCodeInput = ref('')
const checkingCoupon = ref(false)
const couponError = ref('')

const isFreeShipping = computed(() => cartStore.subtotal >= FREE_SHIPPING_THRESHOLD)
const remainingForFreeShipping = computed(() => Math.max(0, FREE_SHIPPING_THRESHOLD - cartStore.subtotal))
const freeShippingPercent = computed(() => {
  if (cartStore.subtotal >= FREE_SHIPPING_THRESHOLD) return 100
  return Math.round((cartStore.subtotal / FREE_SHIPPING_THRESHOLD) * 100)
})

function formatPrice(price) {
  return formatCurrency(price, catalogStore.storeSettings?.currency)
}

async function handleApplyCoupon() {
  const code = couponCodeInput.value.trim().toUpperCase()
  if (!code) return
  checkingCoupon.value = true
  couponError.value = ''
  try {
    const res = await promotionsApi.previewCoupon(code, cartStore.subtotal)
    cartStore.applyCoupon({
      code: res.data.code,
      discount_amount: res.data.discount_amount,
      discount_type: res.data.discount_type,
      description: res.data.description,
    })
    couponCodeInput.value = ''
  } catch (err) {
    couponError.value = err.userMessage || 'كود الخصم غير صالح أو انتهت صلاحيته'
  } finally {
    checkingCoupon.value = false
  }
}
</script>

<style scoped>
.text-navy {
  color: #1A2330;
}
.text-jarir-red {
  color: #D4070E;
}

.page-heading {
  font-size: 1.5rem;
  font-weight: 800;
  color: #1A2330;
}

.items-count-badge {
  font-size: 0.95rem;
  color: #6b7280;
  font-weight: 600;
}

.cart-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}

@media (min-width: 960px) {
  .cart-layout {
    grid-template-columns: 1fr 360px;
  }
}

.cart-product-title {
  color: #1A2330;
  font-weight: 700;
  font-size: 0.98rem;
  line-height: 1.4;
  transition: color 0.15s ease;
}

.cart-product-title:hover {
  color: #D4070E;
}

.cart-product-img {
  background-color: #ffffff;
  border-color: #e5e7eb !important;
}

.qty-control {
  border-color: #d1d5db !important;
  background: #ffffff;
}

.shipping-track {
  height: 6px;
}
.shipping-fill {
  height: 100%;
  transition: width 0.3s ease;
}

.coupon-input {
  border: 1px solid #d1d5db;
  border-radius: 2px;
  padding: 6px 10px;
  font-size: 0.85rem;
  background: #ffffff;
}
.coupon-input:focus {
  outline: none;
  border-color: #1A2330;
}
</style>
