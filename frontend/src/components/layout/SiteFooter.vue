<script setup>
import { computed, shallowRef } from 'vue'
import { useI18n } from 'vue-i18n'
import { storeApi } from '@/api'
import { useCatalogStore } from '@/stores/catalog'

const { locale, t } = useI18n()
const catalogStore = useCatalogStore()
const isArabic = computed(() => locale.value === 'ar')

const storeName = computed(() => catalogStore.storeSettings?.store_name || 'رَوْنَق')
const storeTagline = computed(() => catalogStore.storeSettings?.tagline || 'رونقكِ بأفضل سعر')
const displayStoreName = computed(() => (isArabic.value ? storeName.value : t('brand.name')))
const displayTagline = computed(() => (isArabic.value ? storeTagline.value : t('brand.slogan')))
const storeLogo = computed(() => catalogStore.storeSettings?.logo || '/assets/rawnaq/logo-mark.svg')
const footerDescription = computed(() => isArabic.value
  ? 'منصة رَوْنَق للجمال — دليلك العربي لمقارنة أسعار العطور، المكياج، العناية، المكملات والأزياء عبر أشهر المتاجر الموثوقة في السعودية والخليج.'
  : 'Rawnaq Beauty — your curated guide to compare perfume, makeup, skincare, supplement & fashion deals across trusted Saudi & GCC retailers.')

const trustPillars = computed(() => isArabic.value ? [
  { icon: 'mdi-shield-check-outline', title: 'منتجات أصلية 100%', desc: 'روابط موثقة من المتاجر الرسمية فقط' },
  { icon: 'mdi-scale-balance', title: 'مقارنة أسعار فورية', desc: 'أقل سعر متاح عبر الشركاء بلمحة' },
  { icon: 'mdi-ticket-percent-outline', title: 'أكواد خصم فعالة', desc: 'كوبونات وعروض محدثة مع كل عرض' },
  { icon: 'mdi-refresh', title: 'تحديث مستمر للتوفر', desc: 'تحقق تلقائي من الأسعار والمخزون' },
] : [
  { icon: 'mdi-shield-check-outline', title: '100% Authentic Retailers', desc: 'Verified HTTPS links to official stores' },
  { icon: 'mdi-scale-balance', title: 'Instant Price Compare', desc: 'See the lowest SAR price at a glance' },
  { icon: 'mdi-ticket-percent-outline', title: 'Active Coupon Codes', desc: 'Copy store coupons right alongside offers' },
  { icon: 'mdi-refresh', title: 'Daily Availability Sync', desc: 'Price & stock checked automatically' },
])

const newsletterEmail = shallowRef('')
const subscribing = shallowRef(false)
const newsletterMessage = shallowRef('')

async function subscribeNewsletter() {
  if (!newsletterEmail.value) return
  subscribing.value = true
  newsletterMessage.value = ''
  try {
    await storeApi.subscribeToNewsletter(newsletterEmail.value)
    newsletterMessage.value = isArabic.value ? 'تم اشتراكك في النشرة البريدية بنجاح!' : 'Subscribed successfully!'
    newsletterEmail.value = ''
  } catch (err) {
    newsletterMessage.value = err.userMessage || (isArabic.value ? 'حدث خطأ، يرجى المحاولة لاحقاً.' : 'An error occurred. Please try again.')
  } finally {
    subscribing.value = false
  }
}
</script>

<template>
  <footer class="store-footer">
    <!-- Pre-footer Trust Pillars (Nice One Editorial Band) -->
    <div class="trust-band">
      <div class="site-container trust-grid">
        <div v-for="pillar in trustPillars" :key="pillar.title" class="trust-item">
          <div class="trust-icon-circle">
            <v-icon size="22" color="#9E1F63">{{ pillar.icon }}</v-icon>
          </div>
          <div>
            <div class="trust-title">{{ pillar.title }}</div>
            <div class="trust-desc">{{ pillar.desc }}</div>
          </div>
        </div>
      </div>
    </div>

    <!-- Main Obsidian Footer -->
    <div class="footer-surface">
      <div class="site-container py-10">
        <div class="footer-grid">
          <div class="footer-brand-col">
            <div class="d-flex align-center ga-3 mb-3">
              <img :src="storeLogo" :alt="displayStoreName" height="36" class="footer-logo" />
              <div>
                <div class="font-weight-black text-body-1 text-white">{{ displayStoreName }}</div>
                <div class="text-caption footer-tagline font-weight-bold">{{ displayTagline }}</div>
              </div>
            </div>
            <p class="text-caption footer-desc mb-5 line-height-relaxed">
              {{ footerDescription }}
            </p>

            <div class="newsletter-box">
              <div class="text-caption font-weight-bold text-white mb-2">{{ $t('footer.newsletterPrompt') }}</div>
              <form @submit.prevent="subscribeNewsletter" class="newsletter-form">
                <input
                  v-model="newsletterEmail"
                  type="email"
                  :placeholder="$t('footer.newsletterPlaceholder')"
                  :aria-label="$t('footer.newsletterPlaceholder')"
                  required
                  class="newsletter-input"
                />
                <button type="submit" class="newsletter-btn" :disabled="subscribing">
                  {{ $t('footer.subscribe') }}
                </button>
              </form>
              <div v-if="newsletterMessage" class="text-caption mt-2" style="color: #6ee7b7;">
                {{ newsletterMessage }}
              </div>
            </div>
          </div>

          <div class="footer-links-col">
            <h2 class="footer-heading">{{ $t('footer.servicesHeading', { name: displayStoreName }) }}</h2>
            <ul class="footer-list">
              <li><router-link to="/category/skincare">{{ $t('home.skincareSection') }}</router-link></li>
              <li><router-link to="/category/makeup">{{ $t('home.makeupSection') }}</router-link></li>
              <li><router-link to="/category/perfumes">{{ $t('home.perfumesSection') }}</router-link></li>
              <li><router-link to="/category/all">{{ $t('nav.storeDepartments') }}</router-link></li>
            </ul>
          </div>

          <div class="footer-links-col">
            <h2 class="footer-heading">{{ $t('footer.customerServiceHeading') }}</h2>
            <ul class="footer-list">
              <li><router-link to="/customer-care">{{ $t('footer.faq') }}</router-link></li>
              <li><router-link to="/compare">{{ $t('nav.compare') }}</router-link></li>
              <li><router-link to="/wishlist">{{ $t('nav.wishlist') }}</router-link></li>
              <li><router-link to="/affiliate-disclosure">{{ $t('affiliate.learnMore') }}</router-link></li>
            </ul>
          </div>

          <div class="footer-links-col">
            <h2 class="footer-heading">{{ $t('footer.aboutHeading', { name: displayStoreName }) }}</h2>
            <ul class="footer-list">
              <li><router-link to="/about">{{ $t('footer.aboutUs') }}</router-link></li>
              <li><router-link to="/blog">{{ $t('footer.blog') }}</router-link></li>
              <li><router-link to="/affiliate-disclosure">{{ $t('nav.affiliateDisclosure') }}</router-link></li>
            </ul>
          </div>
        </div>
      </div>

      <div class="footer-bottom">
        <div class="site-container d-flex flex-column flex-md-row justify-space-between align-center ga-3 text-caption">
          <p class="footer-disclosure mb-0 text-center text-md-start">{{ $t('affiliate.disclosure') }}</p>
          <span class="footer-copyright text-no-wrap">{{ $t('footer.rights') }}</span>
        </div>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.store-footer {
  margin-top: auto;
}

.trust-band {
  background: #F9F9F9;
  border-top: 1px solid var(--jarir-border);
  border-bottom: 1px solid var(--jarir-border);
  padding-block: 24px;
}

.trust-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 18px;
}

@media (min-width: 960px) {
  .trust-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.trust-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.trust-icon-circle {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--midad-primary-light);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.trust-title {
  font-size: 0.84rem;
  font-weight: 800;
  color: var(--midad-obsidian);
}

.trust-desc {
  font-size: 0.74rem;
  color: var(--midad-text-secondary);
}

.footer-surface {
  background: #141414;
  color: #E5E5E5;
}

.footer-logo {
  width: 40px;
  height: 40px;
  object-fit: contain;
  border-radius: 10px;
}

.footer-tagline {
  color: #F4C8DA;
}

.footer-desc {
  color: #B8B8B8;
  line-height: 1.7;
}

.footer-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 32px;
}

@media (min-width: 960px) {
  .footer-grid {
    grid-template-columns: 1.6fr 1fr 1fr 0.9fr;
  }
}

.footer-heading {
  color: #FFFFFF;
  font-size: 0.92rem;
  font-weight: 800;
  margin-bottom: 14px;
}

.footer-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.footer-list a {
  color: #BDBDBD;
  text-decoration: none;
  font-size: 0.84rem;
  transition: color 0.15s ease;
}

.footer-list a:hover {
  color: #FFFFFF;
  text-decoration: underline;
}

.newsletter-form {
  display: flex;
  gap: 8px;
}

.newsletter-input {
  flex: 1;
  min-width: 0;
  background: #242424;
  border: 1px solid #383838;
  border-radius: 999px;
  padding: 8px 16px;
  color: #FFFFFF;
  font-size: 0.82rem;
}

.newsletter-input::placeholder {
  color: #9A9A9A;
}

.newsletter-input:focus {
  border-color: var(--midad-primary);
  outline: none;
}

.newsletter-btn {
  background: var(--midad-primary);
  color: #FFFFFF;
  border: none;
  border-radius: 999px;
  padding: 8px 20px;
  font-size: 0.82rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: background 0.15s ease;
}

.newsletter-btn:hover:not(:disabled) {
  background: var(--midad-primary-hover);
}

.footer-bottom {
  background: #0D0D0D;
  border-top: 1px solid #242424;
  padding-block: 16px;
}

.footer-disclosure,
.footer-copyright {
  color: #9A9A9A;
}
</style>
