<template>
  <v-navigation-drawer
    v-model="isOpen"
    temporary
    location="left"
    width="380"
    class="mini-cart-drawer"
  >
    <!-- Drawer Header -->
    <div class="pa-4 border-b d-flex align-center justify-space-between bg-white">
      <div class="d-flex align-center gap-2">
        <v-icon color="#D4070E" size="22">mdi-cart</v-icon>
        <span class="font-weight-bold text-body-1">سلة التسوق ({{ cartStore.totalItems }})</span>
      </div>
      <v-btn icon="mdi-close" variant="text" size="small" @click="isOpen = false" />
    </div>

    <!-- Free Shipping Progress Threshold (200 SAR threshold) -->
    <div class="pa-3 bg-red-lighten-5 border-b text-caption">
      <div v-if="remainingForFreeShipping > 0" class="d-flex align-center justify-space-between mb-1">
        <span>أضف بقيمة <strong>{{ formatPrice(remainingForFreeShipping) }}</strong> للحصول على <strong>شحن مجاني</strong>!</span>
      </div>
      <div v-else class="text-success font-weight-bold d-flex align-center gap-1">
        <v-icon size="16" color="#059669">mdi-check-circle</v-icon>
        <span>تهانينا! طلبيتك مؤهلة للشحن المجاني</span>
      </div>
      <v-progress-linear
        :model-value="freeShippingProgress"
        color="#D4070E"
        height="6"
        rounded
        class="mt-1"
      />
    </div>

    <!-- Empty State -->
    <div v-if="cartStore.isEmpty" class="pa-8 text-center">
      <v-icon size="64" color="#d1d5db" class="mb-3">mdi-cart-outline</v-icon>
      <div class="text-body-1 font-weight-bold mb-2">سلتك فارغة</div>
      <div class="text-caption text-grey mb-6">استكشف المنتجات وأضف ما يعجبك إلى سلتك</div>
      <v-btn
        color="#D4070E"
        class="text-white font-weight-bold px-6 jarir-btn-primary"
        to="/category/all"
        @click="isOpen = false"
        elevation="0"
      >
        تصفح المنتجات
      </v-btn>
    </div>

    <!-- Items List -->
    <div v-else class="drawer-items-wrapper pa-3">
      <div
        v-for="item in cartStore.items"
        :key="item.product.id"
        class="mini-cart-item jarir-card pa-3 mb-2 d-flex align-center gap-3 bg-white"
      >
        <v-img
          :src="item.product.primary_image || '/placeholder-product.svg'"
          width="54"
          height="54"
          cover
          class="border rounded-xs flex-shrink-0"
        />
        <div class="flex-grow-1 overflow-hidden">
          <router-link
            :to="`/product/${item.product.slug}`"
            class="item-title text-caption font-weight-bold text-decoration-none d-block text-truncate"
            @click="isOpen = false"
          >
            {{ item.product.name }}
          </router-link>
          <div class="item-price text-caption font-weight-bold text-jarir-red mt-1">
            {{ formatPrice(item.product.price) }}
          </div>
          
          <div class="d-flex align-center justify-space-between mt-2">
            <div class="qty-pill d-flex align-center border rounded-xs">
              <button
                class="qty-btn"
                @click="cartStore.updateQuantity(item.product.id, item.quantity - 1)"
              >
                -
              </button>
              <span class="px-2 text-caption font-weight-bold">{{ item.quantity }}</span>
              <button
                class="qty-btn"
                @click="cartStore.updateQuantity(item.product.id, item.quantity + 1)"
                :disabled="item.quantity >= item.product.stock_quantity"
              >
                +
              </button>
            </div>

            <button
              class="remove-btn text-caption text-grey hover-red"
              @click="cartStore.removeItem(item.product.id)"
            >
              حذف
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Drawer Footer (Total & Checkout) -->
    <template v-if="!cartStore.isEmpty" #append>
      <div class="pa-4 bg-white border-t">
        <div class="d-flex justify-space-between align-center mb-3">
          <span class="text-caption text-grey-darken-1">المجموع الفرعي (شامل الضريبة):</span>
          <span class="text-h6 font-weight-black text-jarir-red">{{ formatPrice(cartStore.subtotal) }}</span>
        </div>

        <v-btn
          color="#D4070E"
          size="large"
          block
          class="jarir-btn-primary mb-2 text-white font-weight-bold"
          to="/checkout"
          @click="isOpen = false"
          elevation="0"
        >
          متابعة الدفع
          <v-icon end icon="mdi-arrow-left" />
        </v-btn>

        <v-btn
          variant="outlined"
          color="#1A2330"
          block
          class="jarir-btn-outline font-weight-bold"
          to="/cart"
          @click="isOpen = false"
        >
          عرض وتعديل السلة
        </v-btn>
      </div>
    </template>
  </v-navigation-drawer>
</template>

<script setup>
import { computed } from 'vue'
import { useCartStore } from '@/stores/cart'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:modelValue'])

const isOpen = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const cartStore = useCartStore()
const catalogStore = useCatalogStore()

const FREE_SHIPPING_THRESHOLD = 200

const remainingForFreeShipping = computed(() => {
  const current = cartStore.subtotal
  return Math.max(0, FREE_SHIPPING_THRESHOLD - current)
})

const freeShippingProgress = computed(() => {
  const progress = (cartStore.subtotal / FREE_SHIPPING_THRESHOLD) * 100
  return Math.min(100, Math.round(progress))
})

function formatPrice(price) {
  return formatCurrency(price, catalogStore.storeSettings?.currency)
}
</script>

<style scoped>
.mini-cart-drawer {
  background: #f8fafc;
}

.text-jarir-red {
  color: #D4070E !important;
}

.item-title {
  color: #1A2330;
  max-width: 220px;
}
.item-title:hover {
  color: #D4070E;
}

.qty-pill {
  background: #ffffff;
  border-color: #e5e7eb !important;
}

.qty-btn {
  background: transparent;
  border: none;
  width: 24px;
  height: 24px;
  cursor: pointer;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #4b5563;
}
.qty-btn:hover {
  background: #f1f5f9;
}

.remove-btn {
  background: transparent;
  border: none;
  cursor: pointer;
  color: #ef4444;
}
.remove-btn:hover {
  text-decoration: underline;
}

.drawer-items-wrapper {
  max-height: calc(100vh - 280px);
  overflow-y: auto;
}
</style>
