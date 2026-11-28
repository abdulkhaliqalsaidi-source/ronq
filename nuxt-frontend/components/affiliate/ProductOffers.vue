<script setup lang="ts">
import { computed, onMounted, ref, shallowRef, watch } from 'vue'
import { affiliateApi } from '~/composables/useApi'
import type { AffiliateOffer } from '~/types/catalog'
import OfferCard from './OfferCard.vue'

const props = withDefaults(defineProps<{
  productSlug: string
  initialOffers?: AffiliateOffer[]
}>(), {
  initialOffers: () => [],
})

const emit = defineEmits<{
  (e: 'loaded', offers: AffiliateOffer[]): void
}>()

const offers = ref<AffiliateOffer[]>(props.initialOffers || [])
const loading = shallowRef(false)
const errorMessage = shallowRef(false)

const sortedOffers = computed(() =>
  [...offers.value].sort((a, b) => {
    const group = (offer: AffiliateOffer) =>
      offer.is_stale ? 3 : offer.in_stock === true ? 0 : offer.in_stock === null ? 1 : 2
    const priceA = Number(a.price_sar ?? a.price ?? 0)
    const priceB = Number(b.price_sar ?? b.price ?? 0)
    return group(a) - group(b) || priceA - priceB
  })
)

async function loadOffers(slug: string) {
  loading.value = true
  errorMessage.value = false
  try {
    const { data } = await affiliateApi.getProductOffers(slug)
    offers.value = Array.isArray(data.offers) ? data.offers : []
    emit('loaded', offers.value)
  } catch {
    offers.value = []
    emit('loaded', [])
    errorMessage.value = true
  } finally {
    loading.value = false
  }
}

watch(
  () => props.initialOffers,
  (val) => {
    if (Array.isArray(val) && val.length) {
      offers.value = val
      emit('loaded', val)
    }
  }
)

watch(
  () => props.productSlug,
  (slug, prev) => {
    if (slug && slug !== prev) void loadOffers(slug)
  }
)

onMounted(() => {
  if (props.productSlug && !offers.value.length) {
    void loadOffers(props.productSlug)
  } else if (offers.value.length) {
    emit('loaded', offers.value)
  }
})
</script>

<template>
  <section class="product-offers mt-5" aria-labelledby="offers-heading">
    <div class="d-flex flex-wrap align-end justify-space-between ga-2 mb-4">
      <div>
        <h2 id="offers-heading" class="text-h6 font-weight-black text-navy">{{ $t('affiliate.comparePrices') }}</h2>
        <p class="text-caption text-grey-darken-1 mb-0">{{ $t('affiliate.priceDisclaimer') }}</p>
      </div>
      <v-chip v-if="!loading && offers.length" size="small" variant="tonal" color="primary">
        {{ $t('affiliate.offerCount', { count: offers.length }) }}
      </v-chip>
    </div>

    <v-skeleton-loader v-if="loading" type="article, article" />
    <v-alert v-else-if="errorMessage" type="warning" variant="tonal" density="comfortable">
      {{ $t('affiliate.loadError') }}
    </v-alert>
    <v-alert v-else-if="!offers.length" type="info" variant="tonal" density="comfortable">
      {{ $t('affiliate.noOffers') }}
    </v-alert>
    <div v-else class="offer-list">
      <OfferCard v-for="offer in sortedOffers" :key="offer.id" :offer="offer" />
    </div>

    <p class="affiliate-disclosure text-caption mt-4 mb-0">{{ $t('affiliate.disclosure') }}</p>
  </section>
</template>

<style scoped>
.text-navy { color: var(--midad-text, #2C1810); }
.offer-list { display: grid; gap: .75rem; }
.affiliate-disclosure { color: var(--midad-text-secondary, #6B4A3A); line-height: 1.6; }
</style>
