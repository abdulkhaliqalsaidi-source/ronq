<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { storeApi } from '@/api'
import { usePageSeo } from '@/composables/usePageSeo'

usePageSeo()

const route = useRoute()
const storeSettings = ref(null)
const whatsappUrl = computed(() => {
  const phone = String(storeSettings.value?.whatsapp_number || '').replace(/\D/g, '')
  return phone ? `https://wa.me/${phone}` : ''
})
const pages = {
  customerCare: {
    title: 'مساعدة التسوق بالعمولة',
    intro: 'رَوْنَق دليل لاكتشاف ومقارنة عروض العناية والجمال والعطور والمكملات والأزياء من المتاجر الشريكة، ويُستكمل الشراء على موقع البائع.',
    icon: 'mdi-help-circle-outline',
    actions: [{ label: 'مقارنة المنتجات', to: '/compare' }, { label: 'الإفصاح عن العمولة', to: '/affiliate-disclosure' }],
    points: [
      'كيف أشتري؟ اختر عرض المتجر الأنسب من حيث السعر والتوفر، ثم أكمل الطلب والدفع على موقع البائع الرسمي.',
      'من يحدد السعر والتوفر؟ يعرض رَوْنَق أحدث بيانات الشركاء مثل سيفورا وآي هيرب وغولدن سنت ونامشي؛ وقد تتغير التفاصيل لدى البائع.',
      'من يتولى التوصيل والإرجاع وضمان الأصالة؟ يتولاها المتجر الشريك الذي تتم منه عملية الشراء.',
      'كيف أتواصل بشأن طلب لدى بائع؟ استخدم خدمة العملاء وسياسة الإرجاع المنشورتين على موقع ذلك البائع.',
    ],
  },
  about: {
    title: 'عن منصة رَوْنَق للجمال',
    intro: 'رَوْنَق دليل عربي متخصص في الجمال والعناية بالبشرة والعطور والمكملات والأزياء لمقارنة العروض بين أبرز متاجر السعودية والخليج.',
    icon: 'mdi-flower-tulip-outline',
    actions: [{ label: 'تصفح الأقسام', to: '/category/all' }, { label: 'خدمة العملاء', to: '/customer-care' }],
    points: [
      'تصفح منتجات العناية بالبشرة، المكياج، العطور، الشعر، المكملات والأزياء حسب الفئة والعلامة التجارية.',
      'قارن الأسعار والتوفر وأكواد الخصم المعروضة من المتاجر الشريكة الموثوقة.',
      'انتقل مباشرة إلى المتجر الرسمي لإتمام الشراء بأمان والاستفادة من خدمات التوصيل والإرجاع.',
    ],
  },
}

const page = computed(() => pages[route.meta.infoPage] || pages.customerCare)

function loadPageData() {
  storeApi.getSettings().then(({ data }) => { storeSettings.value = data }).catch(() => {})
}

watch(() => route.meta.infoPage, loadPageData, { immediate: true })
</script>

<template>
  <main class="site-container info-page">
    <nav class="breadcrumbs"><router-link to="/">الرئيسية</router-link><v-icon size="15">mdi-chevron-left</v-icon><span>{{ page.title }}</span></nav>
    <header class="info-heading"><span class="info-icon"><v-icon size="30">{{ page.icon }}</v-icon></span><div><h1>{{ page.title }}</h1><p>{{ page.intro }}</p></div></header>
    <div v-if="page.points.length" class="info-points">
      <article v-for="(point, index) in page.points" :key="point"><span>{{ String(index + 1).padStart(2, '0') }}</span><p>{{ point }}</p></article>
    </div>
    <section v-if="route.meta.infoPage === 'customerCare' && whatsappUrl" class="contact-panel">
      <span><v-icon>mdi-whatsapp</v-icon> تواصل معنا عبر واتساب</span>
      <a :href="whatsappUrl" target="_blank" rel="noopener noreferrer">بدء محادثة <v-icon size="16">mdi-open-in-new</v-icon></a>
    </section>
    <div v-if="page.actions.length" class="info-actions">
      <router-link v-for="action in page.actions" :key="action.label" :to="action.to">{{ action.label }} <v-icon size="16">mdi-arrow-left</v-icon></router-link>
    </div>
  </main>
</template>

<style scoped>
.info-page { min-height: 60vh; padding-top: 20px; }
.breadcrumbs { display: flex; align-items: center; gap: 7px; margin-bottom: 25px; color: var(--jarir-text-muted); font-size: 13px; }
.breadcrumbs a { color: var(--midad-text); text-decoration: none; }
.info-heading { display: flex; align-items: center; gap: 17px; padding: 24px; border: 1px solid var(--jarir-border); background: #fff; border-radius: var(--jarir-radius-md); }
.info-icon { width: 58px; height: 58px; display: grid; place-items: center; color: var(--midad-primary); background: var(--midad-primary-light); border-radius: var(--jarir-radius-md); }
.info-heading h1 { margin: 0 0 6px; font-size: 24px; color: var(--midad-text); }
.info-heading p { margin: 0; color: var(--jarir-text-secondary); line-height: 1.7; }
.info-points { display: grid; gap: 10px; margin-top: 22px; }
.info-points article { display: flex; align-items: flex-start; gap: 14px; padding: 16px 18px; border: 1px solid var(--jarir-border); background: #fff; border-radius: var(--jarir-radius-md); }
.info-points article > span { color: var(--midad-primary); font-weight: 700; }
.info-points p { margin: 0; color: var(--midad-text); line-height: 1.7; }
.info-actions { display: flex; flex-wrap: wrap; gap: 10px; margin: 22px 0; }
.info-actions a { display: inline-flex; align-items: center; gap: 7px; padding: 10px 15px; border: 1px solid var(--jarir-border); background: #fff; color: var(--midad-text); text-decoration: none; border-radius: var(--jarir-radius-md); }
.info-actions a:hover { border-color: var(--midad-primary); color: var(--midad-primary); }
.contact-panel { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 20px 0; padding: 16px 18px; border: 1px solid var(--jarir-border); background: #fff; border-radius: var(--jarir-radius-md); }
.contact-panel span, .contact-panel a { display: inline-flex; align-items: center; gap: 8px; }
.contact-panel span { color: var(--midad-text); }
.contact-panel span .v-icon { color: #128c5a; }
.contact-panel a { color: var(--midad-primary); text-decoration: none; font-weight: 700; }
@media (max-width: 700px) { .info-heading { align-items: flex-start; padding: 17px; } .info-heading h1 { font-size: 20px; } }
</style>
