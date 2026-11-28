import { createPinia, setActivePinia } from 'pinia'
import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it } from 'vitest'
import { i18n } from '@/i18n'
import ProductCard from '../ProductCard.vue'

function mountCard(product) {
  return mount(ProductCard, {
    props: { product },
    global: {
      plugins: [createPinia(), i18n],
      stubs: {
        RouterLink: {
          props: ['to'],
          template: '<a :href="to"><slot /></a>',
        },
        VIcon: {
          template: '<i class="v-icon-stub"><slot /></i>',
        },
      },
    },
  })
}

describe('ProductCard', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    localStorage.clear()
  })

  it('renders brand eyebrow, discount badge, SAR offer price, and affiliate compare CTA', () => {
    const wrapper = mountCard({
      id: 101,
      name: 'سيروم لاروش بوزيه فيتامين C',
      name_en: 'La Roche-Posay Vitamin C Serum',
      slug: 'lrp-vitc-serum',
      brand_name: 'La Roche-Posay',
      primary_image: '/assets/beauty/products/serum.svg',
      rating_cache: '4.9',
      reviews_count_cache: 42,
      affiliate_summary: { best_price_sar: '200.00', offer_count: 2 },
      best_original_price_sar: '250.00',
    })

    expect(wrapper.find('.brand-eyebrow').text()).toBe('La Roche-Posay')
    expect(wrapper.find('.discount-pill').text()).toContain('20%')
    expect(wrapper.find('.stores-chip').text()).toContain('2')
    expect(wrapper.find('.old-price').exists()).toBe(true)
    expect(wrapper.find('.card-cta').attributes('href')).toBe('/product/lrp-vitc-serum')
    wrapper.unmount()
  })

  it('toggles wishlist and compare states cleanly', async () => {
    const wrapper = mountCard({
      id: 102,
      name: 'عطر عود فاخر',
      slug: 'luxury-oud',
      rating_cache: '0',
      reviews_count_cache: 0,
      affiliate_summary: { best_price_sar: null, offer_count: 0 },
    })

    const [wishlistBtn, compareBtn] = wrapper.findAll('.icon-circle-btn')
    expect(wishlistBtn.attributes('aria-pressed')).toBe('false')
    await wishlistBtn.trigger('click')
    expect(wishlistBtn.attributes('aria-pressed')).toBe('true')

    expect(compareBtn.attributes('aria-pressed')).toBe('false')
    await compareBtn.trigger('click')
    expect(compareBtn.attributes('aria-pressed')).toBe('true')
    wrapper.unmount()
  })
})
