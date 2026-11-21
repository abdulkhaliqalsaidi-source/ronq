<template>
  <article class="jarir-product-card" :id="`product-card-${product.id}`">
    <div class="product-photo">
      <span v-if="product.is_preorder" class="preorder-badge">طلب مسبق</span>
      <span v-else-if="product.item_type === 'digital'" class="digital-badge">بطاقة رقمية</span>
      <span v-else-if="discountPercent" class="saving-badge">-{{ discountPercent }}%</span>
      <div class="product-actions-top">
        <button
          class="icon-action-btn"
          type="button"
          :aria-label="saved ? 'إزالة من المفضلة' : 'أضف إلى المفضلة'"
          :aria-pressed="saved"
          @click="toggleWishlist"
          title="المفضلة"
        >
          <v-icon size="18">{{ saved ? 'mdi-heart' : 'mdi-heart-outline' }}</v-icon>
        </button>
        <button
          class="icon-action-btn mt-1"
          type="button"
          :aria-label="compared ? 'إزالة من المقارنة' : 'أضف للمقارنة'"
          :aria-pressed="compared"
          @click="toggleCompare"
          title="مقارنة"
        >
          <v-icon size="17">{{ compared ? 'mdi-scale-balance' : 'mdi-scale-balance' }}</v-icon>
        </button>
      </div>
      <router-link :to="`/product/${product.slug}`" class="product-photo-link">
        <img :src="product.primary_image || '/placeholder-product.svg'" :alt="product.name" loading="lazy" />
      </router-link>
    </div>

    <div class="product-info">
      <router-link :to="`/product/${product.slug}`" class="product-name">{{ product.name }}</router-link>
      <div class="product-prices">
        <del v-if="product.compare_at_price">{{ formatPrice(product.compare_at_price) }}</del>
        <strong>{{ formatPrice(product.price) }}</strong>
      </div>
      <button
        class="add-to-cart"
        type="button"
        :disabled="!canAddToCart || product.is_in_stock === false"
        :id="`quick-add-${product.id}`"
        @click="addToCart"
      >
        <v-icon size="18">mdi-cart-plus</v-icon>
        <span>{{ product.is_preorder ? 'طلب مسبق الآن' : product.is_in_stock === false ? 'غير متوفر' : added ? 'تمت الإضافة' : canAddToCart ? 'أضف إلى السلة' : 'جارٍ تحميل الكتالوج' }}</span>
      </button>
      <span class="sr-only" aria-live="polite">{{ added ? 'تمت إضافة المنتج إلى السلة' : '' }}</span>
    </div>
  </article>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useCartStore } from '@/stores/cart'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'
import { useCatalogStore } from '@/stores/catalog'
import { formatCurrency } from '@/utils/currency'

const props = defineProps({ product: { type: Object, required: true } })
const cartStore = useCartStore()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()
const catalogStore = useCatalogStore()
const added = ref(false)

const discountPercent = computed(() => {
  const oldPrice = Number(props.product.compare_at_price)
  const price = Number(props.product.price)
  return oldPrice > price && price >= 0 ? Math.round(((oldPrice - price) / oldPrice) * 100) : 0
})
const saved = computed(() => wishlistStore.has(props.product.id))
const compared = computed(() => compareStore.has(props.product.id))
const canAddToCart = computed(() => Number.isInteger(props.product.id))

function formatPrice(price) {
  return formatCurrency(price, catalogStore.storeSettings?.currency)
}

function addToCart() {
  if (!canAddToCart.value || props.product.is_in_stock === false) return
  cartStore.addItem(props.product, 1)
  added.value = true
  window.setTimeout(() => { added.value = false }, 1800)
}

function toggleWishlist() {
  wishlistStore.toggle(props.product)
}

function toggleCompare() {
  compareStore.toggle(props.product)
}
</script>

<style scoped>
.jarir-product-card { min-width: 0; overflow: hidden; display: flex; flex-direction: column; border: 1px solid #e5e7eb; background: #fff; }
.product-photo { position: relative; height: 195px; padding: 15px; background: #fff; }
.product-photo-link { width: 100%; height: 100%; display: grid; place-items: center; }
.product-photo img { width: 100%; height: 100%; object-fit: contain; }
.saving-badge { position: absolute; z-index: 1; top: 10px; inset-inline-start: 10px; padding: 4px 7px; color: #fff; background: var(--jarir-red); font-size: 12px; font-weight: 700; }
.preorder-badge { position: absolute; z-index: 1; top: 10px; inset-inline-start: 10px; padding: 4px 7px; color: #fff; background: #1e3a8a; font-size: 12px; font-weight: 700; border-radius: 2px; }
.digital-badge { position: absolute; z-index: 1; top: 10px; inset-inline-start: 10px; padding: 4px 7px; color: #fff; background: #059669; font-size: 12px; font-weight: 700; border-radius: 2px; }
.product-actions-top {
  position: absolute;
  z-index: 2;
  top: 8px;
  inset-inline-end: 8px;
  display: flex;
  flex-direction: column;
}
.icon-action-btn {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border: 1px solid #e5e7eb;
  border-radius: 50%;
  color: #374151;
  background: #fff;
  cursor: pointer;
  transition: all 0.15s ease;
}
.icon-action-btn:hover,
.icon-action-btn[aria-pressed="true"] {
  border-color: var(--jarir-red);
  color: var(--jarir-red);
}
.product-info { min-height: 145px; display: flex; flex: 1; flex-direction: column; gap: 9px; padding: 12px 13px 13px; border-top: 1px solid #f1f2f4; }
.product-name { min-height: 40px; display: -webkit-box; overflow: hidden; color: #273444; text-decoration: none; font-size: 13px; line-height: 1.55; -webkit-box-orient: vertical; -webkit-line-clamp: 2; }
.product-name:hover { color: var(--jarir-red); }
.product-prices { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; }
.product-prices strong { color: var(--jarir-red); font-size: 15px; white-space: nowrap; }
.product-prices del { color: #7c889b; font-size: 12px; white-space: nowrap; }
.add-to-cart { min-height: 34px; display: flex; align-items: center; justify-content: center; gap: 7px; margin-top: auto; border: 1px solid var(--jarir-red); color: var(--jarir-red); background: #fff; font-size: 12px; font-weight: 700; cursor: pointer; }
.add-to-cart:hover:not(:disabled) { color: #fff; background: var(--jarir-red); }
.add-to-cart:disabled { border-color: #d9dde4; color: #7c889b; background: #f3f4f6; cursor: not-allowed; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; }

@media (max-width: 640px) {
  .product-photo { height: 152px; padding: 10px; }
  .product-info { min-height: 140px; gap: 7px; padding: 10px; }
  .product-name { font-size: 12px; }
  .product-prices strong { font-size: 15px; }
  .add-to-cart { min-height: 32px; font-size: 11px; }
}
</style>
