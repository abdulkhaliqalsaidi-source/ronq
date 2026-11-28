import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { i18n } from '@/i18n'
import ProductOffers from '../ProductOffers.vue'

const { getProductOffers } = vi.hoisted(() => ({ getProductOffers: vi.fn() }))

vi.mock('@/api', () => ({ affiliateApi: { getProductOffers } }))
vi.mock('../OfferCard.vue', () => ({
  default: { props: ['offer'], template: '<div class="offer-card">{{ offer.id }}</div>' },
}))

function mountOffers() {
  return mount(ProductOffers, {
    props: { productSlug: 'sample-product' },
    global: {
      plugins: [i18n],
      stubs: {
        VChip: true,
        VIcon: true,
        VAlert: { template: '<div><slot /></div>' },
        VSkeletonLoader: true,
      },
    },
  })
}

describe('ProductOffers', () => {
  beforeEach(() => getProductOffers.mockReset())
  afterEach(() => vi.restoreAllMocks())

  it('orders available, unknown, unavailable, then stale offers and emits loaded rows', async () => {
    const offers = [
      { id: 'stale', is_stale: true, in_stock: true, price_sar: '1.00' },
      { id: 'unknown', is_stale: false, in_stock: null, price_sar: '20.00' },
      { id: 'unavailable', is_stale: false, in_stock: false, price_sar: '3.00' },
      { id: 'available', is_stale: false, in_stock: true, price_sar: '30.00' },
    ]
    getProductOffers.mockResolvedValue({ data: { offers } })
    const wrapper = mountOffers()
    await flushPromises()

    expect(wrapper.findAll('.offer-card').map((row) => row.text())).toEqual([
      'available', 'unknown', 'unavailable', 'stale',
    ])
    expect(wrapper.emitted('loaded')?.at(-1)).toEqual([offers])
    wrapper.unmount()
  })

  it('shows an empty state and emits an empty list when the API has no offers', async () => {
    getProductOffers.mockResolvedValue({ data: { offers: [] } })
    const wrapper = mountOffers()
    await flushPromises()

    expect(wrapper.text()).toContain(i18n.global.t('affiliate.noOffers'))
    expect(wrapper.emitted('loaded')?.at(-1)).toEqual([[]])
    wrapper.unmount()
  })

  it('shows an error state when the API request fails', async () => {
    getProductOffers.mockRejectedValue(new Error('offline'))
    const wrapper = mountOffers()
    await flushPromises()

    expect(wrapper.text()).toContain(i18n.global.t('affiliate.loadError'))
    expect(wrapper.emitted('loaded')?.at(-1)).toEqual([[]])
    wrapper.unmount()
  })
})
