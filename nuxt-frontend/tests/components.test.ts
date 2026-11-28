import { describe, expect, it, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createI18n } from 'vue-i18n'
import { createVuetify } from 'vuetify'
import * as components from 'vuetify/components'
import * as directives from 'vuetify/directives'
import ar from '../locales/ar.json'
import en from '../locales/en.json'
import OfferCard from '../components/affiliate/OfferCard.vue'

describe('Affiliate OfferCard component', () => {
  const vuetify = createVuetify({ components, directives })
  const i18n = createI18n({ legacy: false, locale: 'ar', messages: { ar, en } })

  beforeEach(() => {
    setActivePinia(createPinia())
  })

  it('renders merchant affiliate link with strict rel="nofollow sponsored noopener"', () => {
    const wrapper = mount(OfferCard, {
      props: {
        offer: {
          id: 9,
          store: { name: 'سيفورا السعودية', network: 'ArabClicks' },
          price_sar: '245.00',
          original_price_sar: '290.00',
          in_stock: true,
          coupon_code: 'RAWNAQ15',
          redirect_url: '/go/9',
          last_synced_at: '2026-11-20T10:00:00Z',
          is_stale: false,
        },
      },
      global: {
        plugins: [vuetify, i18n],
      },
    })

    const link = wrapper.find('a.visit-store')
    expect(link.exists()).toBe(true)
    expect(link.attributes('href')).toBe('/go/9')
    expect(link.attributes('rel')).toBe('nofollow sponsored noopener')
    expect(wrapper.text()).toContain('سيفورا السعودية')
    expect(wrapper.text()).toContain('RAWNAQ15')
  })
})
