<script setup lang="ts">
import { computed, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { formatCurrency } from '~/utils/currency'
import type { AffiliateOffer } from '~/types/catalog'
import CouponCode from './CouponCode.vue'
import OfferAvailability from './OfferAvailability.vue'
import OfferFreshness from './OfferFreshness.vue'
import StoreLogo from './StoreLogo.vue'

const props = defineProps<{
  offer: AffiliateOffer
}>()

const { locale, t } = useI18n()
const copyMessage = shallowRef('')

const effectivePrice = computed(() => props.offer.price_sar ?? props.offer.price ?? null)
const effectiveOriginalPrice = computed(() => props.offer.original_price_sar ?? props.offer.original_price ?? null)
const effectiveRedirectUrl = computed(() => props.offer.redirect_url || props.offer.click_url || '#')

const canVisit = computed(() => props.offer.is_stale !== true && props.offer.in_stock !== false)
const validOriginalPrice = computed(() => {
  const original = Number(effectiveOriginalPrice.value)
  return Number.isFinite(original) && original > Number(effectivePrice.value)
})

function formatPrice(value: number | string | null | undefined): string {
  return formatCurrency(value, props.offer.currency || 'SAR', locale.value || 'ar')
}

async function copyAndVisit() {
  if (!import.meta.client) return
  try {
    await navigator.clipboard.writeText(props.offer.coupon_code || '')
    copyMessage.value = ''
  } catch {
    copyMessage.value = t('affiliate.copyFailed')
    return
  }
  window.location.assign(effectiveRedirectUrl.value)
}
</script>

<template>
  <article class="offer-card pa-4">
    <div class="d-flex flex-wrap align-center justify-space-between ga-4">
      <StoreLogo :store="offer.store" />
      <div class="offer-price text-end">
        <del v-if="validOriginalPrice" class="text-caption text-grey d-block">{{ formatPrice(effectiveOriginalPrice) }}</del>
        <strong class="text-h5 font-weight-black text-navy">{{ formatPrice(effectivePrice) }}</strong>
        <span class="text-caption text-grey-darken-1 d-block">{{ $t('affiliate.sar') }}</span>
      </div>
    </div>

    <div class="d-flex flex-wrap align-center ga-4 mt-3">
      <OfferAvailability :value="offer.in_stock" />
      <OfferFreshness :synced-at="offer.last_synced_at" :is-stale="offer.is_stale" />
    </div>

    <CouponCode :code="offer.coupon_code" :description="offer.coupon_description" />

    <div class="offer-actions d-flex flex-wrap align-center ga-2 mt-4">
      <a
        class="visit-store"
        :href="effectiveRedirectUrl"
        target="_blank"
        rel="nofollow sponsored noopener"
        :aria-label="$t('affiliate.visitStore', { store: offer.store.name })"
        :aria-disabled="!canVisit"
        :tabindex="canVisit ? 0 : -1"
        :class="{ disabled: !canVisit }"
        @click="canVisit || $event.preventDefault()"
      >
        <v-icon size="18">mdi-open-in-new</v-icon>{{ $t('affiliate.visitStore', { store: offer.store.name }) }}
      </a>
      <v-btn
        v-if="offer.coupon_code"
        variant="outlined"
        size="small"
        :disabled="!canVisit"
        @click="copyAndVisit"
      >
        {{ $t('affiliate.copyAndVisit') }}
      </v-btn>
    </div>
    <div v-if="copyMessage" class="text-caption mt-2" role="status">{{ copyMessage }}</div>
  </article>
</template>

<style scoped>
.offer-card { border: 1px solid var(--jarir-border, #EEEEEE); border-radius: 14px; background: #FFFFFF; min-width: 0; transition: border-color 0.15s ease, box-shadow 0.15s ease; }
.offer-card:hover { border-color: #E2C6D5; box-shadow: var(--jarir-shadow-sm); }
.text-navy { color: var(--midad-obsidian, #181818); }
.offer-price { margin-inline-start: auto; }
.visit-store { display: inline-flex; align-items: center; justify-content: center; gap: .45rem; min-height: 42px; padding: .5rem 1.25rem; background: var(--midad-obsidian, #181818); border-radius: 999px; color: #FFFFFF; font-weight: 800; font-size: .86rem; text-decoration: none; transition: background 0.18s ease; }
.visit-store:hover { background: var(--midad-primary, #9E1F63); }
.visit-store.disabled { background: #A3A3A3; cursor: not-allowed; }
@media (max-width: 480px) { .offer-actions > * { width: 100%; } .offer-price { text-align: start !important; } }
</style>
