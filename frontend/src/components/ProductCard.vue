<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import { useWishlistStore } from '@/stores/wishlist'
import { useCompareStore } from '@/stores/compare'
import { formatCurrency } from '@/utils/currency'

const props = defineProps({ product: { type: Object, required: true } })
const { locale } = useI18n()
const wishlistStore = useWishlistStore()
const compareStore = useCompareStore()

const isArabic = computed(() => locale.value === 'ar')
const displayName = computed(() => (!isArabic.value && props.product.name_en) ? props.product.name_en : props.product.name)
const brandLabel = computed(() => props.product.brand_name || '')
const reviewCount = computed(() => Number(props.product.reviews_count_cache || 0))

const saved = computed(() => wishlistStore.has(props.product.id))
const compared = computed(() => compareStore.has(props.product.id))

const bestPrice = computed(() => props.product.affiliate_summary?.best_price_sar || null)
const offerCount = computed(() => Number(props.product.affiliate_summary?.offer_count || 0))
const originalPrice = computed(() => {
  const orig = Number(props.product.best_original_price_sar)
  const curr = Number(bestPrice.value)
  return Number.isFinite(orig) && Number.isFinite(curr) && orig > curr ? props.product.best_original_price_sar : null
})

const discountPercent = computed(() => {
  if (!originalPrice.value || !bestPrice.value) return 0
  const orig = Number(originalPrice.value)
  const curr = Number(bestPrice.value)
  if (!orig || orig <= curr) return 0
  return Math.round(((orig - curr) / orig) * 100)
})

function formatAffiliatePrice(price) {
  return formatCurrency(price, 'SAR', isArabic.value ? 'ar' : 'en')
}

function toggleWishlist() {
  wishlistStore.toggle(props.product)
}

function toggleCompare() {
  compareStore.toggle(props.product)
}
</script>

<template>
  <article class="nice-product-card" :id="`product-card-${product.id}`">
    <div class="card-media">
      <span v-if="discountPercent > 0" class="discount-pill tabular-nums">
        {{ isArabic ? `خصم ${discountPercent}%` : `${discountPercent}% OFF` }}
      </span>

      <div class="card-actions-top">
        <button
          class="icon-circle-btn"
          :class="{ active: saved }"
          type="button"
          :aria-label="saved ? 'إزالة من المفضلة' : 'أضف إلى المفضلة'"
          :aria-pressed="saved"
          @click="toggleWishlist"
          title="المفضلة"
        >
          <v-icon size="17">{{ saved ? 'mdi-heart' : 'mdi-heart-outline' }}</v-icon>
        </button>
        <button
          class="icon-circle-btn"
          :class="{ active: compared }"
          type="button"
          :aria-label="compared ? 'إزالة من المقارنة' : 'أضف للمقارنة'"
          :aria-pressed="compared"
          @click="toggleCompare"
          title="مقارنة"
        >
          <v-icon size="16">mdi-scale-balance</v-icon>
        </button>
      </div>

      <router-link :to="`/product/${product.slug}`" class="media-link" :aria-label="displayName">
        <img :src="product.primary_image || '/placeholder-product.svg'" :alt="displayName" loading="lazy" />
      </router-link>

      <span v-if="offerCount > 0" class="stores-chip">
        {{ $t('affiliate.offerCount', { count: offerCount }) }}
      </span>
    </div>

    <div class="card-body">
      <div v-if="brandLabel" class="brand-eyebrow text-truncate">
        {{ brandLabel }}
      </div>

      <router-link :to="`/product/${product.slug}`" class="product-title">
        {{ displayName }}
      </router-link>

      <div v-if="reviewCount > 0" class="rating-row tabular-nums">
        <v-icon size="14" color="#D4AF37">mdi-star</v-icon>
        <span class="rating-score">{{ Number(product.rating_cache || 0).toFixed(1) }}</span>
        <span class="rating-count">({{ reviewCount }})</span>
      </div>

      <div class="price-row tabular-nums">
        <template v-if="bestPrice">
          <strong class="current-price">{{ formatAffiliatePrice(bestPrice) }}</strong>
          <del v-if="originalPrice" class="old-price">{{ formatAffiliatePrice(originalPrice) }}</del>
        </template>
        <span v-else class="no-offers-text">{{ $t('affiliate.noOffers') }}</span>
      </div>

      <router-link :to="`/product/${product.slug}`" class="card-cta">
        <v-icon size="15">mdi-open-in-new</v-icon>
        <span>{{ $t('affiliate.comparePrices') }}</span>
      </router-link>
    </div>
  </article>
</template>

<style scoped>
.nice-product-card {
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: #FFFFFF;
  border: 1px solid var(--jarir-border);
  border-radius: 14px;
  overflow: hidden;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.18s ease;
}

.nice-product-card:hover {
  border-color: #E2C6D5;
  box-shadow: var(--jarir-shadow-md);
  transform: translateY(-2px);
}

.card-media {
  position: relative;
  height: 205px;
  background: #F7F7F7;
  padding: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.media-link {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.media-link img {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  transition: transform 0.25s ease;
}

.nice-product-card:hover .media-link img {
  transform: scale(1.04);
}

.discount-pill {
  position: absolute;
  top: 10px;
  inset-inline-start: 10px;
  z-index: 2;
  background: var(--nice-sale, #D81B60);
  color: #FFFFFF;
  font-size: 0.7rem;
  font-weight: 800;
  padding: 3px 9px;
  border-radius: 999px;
}

.card-actions-top {
  position: absolute;
  top: 10px;
  inset-inline-end: 10px;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.icon-circle-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid #EBEBEB;
  background: rgba(255, 255, 255, 0.94);
  color: #444444;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: all 0.15s ease;
}

.icon-circle-btn:hover,
.icon-circle-btn.active {
  border-color: var(--midad-primary);
  color: var(--midad-primary);
  background: var(--midad-primary-light);
}

.stores-chip {
  position: absolute;
  bottom: 8px;
  inset-inline-start: 10px;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid #EAEAEA;
  color: var(--midad-obsidian);
  font-size: 0.68rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 999px;
}

.card-body {
  display: flex;
  flex-direction: column;
  flex: 1;
  padding: 12px 13px 13px;
  gap: 6px;
}

.brand-eyebrow {
  font-size: 0.72rem;
  font-weight: 700;
  color: var(--midad-text-secondary);
  letter-spacing: 0.02em;
}

.product-title {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  min-height: 40px;
  font-size: 0.84rem;
  font-weight: 700;
  line-height: 1.45;
  color: var(--midad-obsidian);
  text-decoration: none;
}

.product-title:hover {
  color: var(--midad-primary);
}

.rating-row {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 0.74rem;
}

.rating-score {
  font-weight: 800;
  color: var(--midad-obsidian);
}

.rating-count {
  color: var(--jarir-text-muted);
}

.price-row {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px 8px;
  margin-top: 2px;
}

.current-price {
  font-size: 1rem;
  font-weight: 900;
  color: var(--midad-obsidian);
}

.old-price {
  font-size: 0.76rem;
  color: var(--jarir-text-muted);
}

.no-offers-text {
  font-size: 0.74rem;
  color: var(--jarir-text-muted);
}

.card-cta {
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 36px;
  border-radius: 999px;
  background: #F5F5F7;
  color: var(--midad-obsidian);
  font-size: 0.78rem;
  font-weight: 800;
  text-decoration: none;
  border: 1px solid #EAEAEA;
  transition: all 0.18s ease;
}

.nice-product-card:hover .card-cta,
.card-cta:hover {
  background: var(--midad-obsidian);
  color: #FFFFFF;
  border-color: var(--midad-obsidian);
}

@media (max-width: 640px) {
  .card-media {
    height: 168px;
    padding: 12px;
  }
  .card-body {
    padding: 10px 10px 11px;
    gap: 5px;
  }
  .product-title {
    font-size: 0.78rem;
    min-height: 36px;
  }
  .current-price {
    font-size: 0.92rem;
  }
}
</style>
