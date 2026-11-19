<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { storeApi } from '@/api'

const route = useRoute()
const branches = ref([])
const branchesLoaded = ref(false)
const heroSlides = ref([])
const storeSettings = ref(null)
const branchCityFilter = ref('الكل')
const branchSearchText = ref('')

const branchCities = computed(() => {
  const set = new Set(['الكل'])
  branches.value.forEach((b) => {
    if (b.city) set.add(b.city)
  })
  return Array.from(set)
})

const filteredBranches = computed(() => {
  return branches.value.filter((b) => {
    const matchCity = branchCityFilter.value === 'الكل' || b.city === branchCityFilter.value
    const matchSearch =
      !branchSearchText.value.trim() ||
      b.name.toLowerCase().includes(branchSearchText.value.trim().toLowerCase()) ||
      (b.address && b.address.toLowerCase().includes(branchSearchText.value.trim().toLowerCase()))
    return matchCity && matchSearch
  })
})
const whatsappUrl = computed(() => {
  const phone = String(storeSettings.value?.whatsapp_number || '').replace(/\D/g, '')
  return phone ? `https://wa.me/${phone}` : ''
})
const pages = {
  branches: {
    title: 'معارض مِداد',
    intro: 'اعثر على عناوين معارضنا وساعات العمل وبيانات التواصل.',
    icon: 'mdi-map-marker-outline',
    actions: [{ label: 'تصفح المنتجات', to: '/category/all' }, { label: 'خدمة العملاء', to: '/customer-care' }],
    points: [],
  },
  customerCare: {
    title: 'خدمة العملاء والأسئلة الشائعة',
    intro: 'معلومات تساعدك على التسوق وتتبع الطلبات.',
    icon: 'mdi-help-circle-outline',
    actions: [{ label: 'تتبع طلبك', to: '/track' }, { label: 'سياسة الإرجاع', to: '/returns' }],
    points: ['كيف أتتبع طلبي؟ أدخل رقم الطلب ورقم الجوال في صفحة تتبع الطلب.', 'ما طرق الدفع المتاحة؟ تظهر الطرق المتاحة عند إتمام الطلب.', 'متى يصل طلبي؟ تعتمد المدة على المدينة وتوفر المنتج، ويؤكدها المتجر بعد الطلب.', 'كيف أتواصل بشأن منتج؟ استخدم بيانات خدمة العملاء التي يضيفها المتجر في إعداداته.'],
  },
  returns: {
    title: 'الإرجاع والاستبدال',
    intro: 'تعرّف على سياسة الإرجاع المعتمدة للمتجر قبل تقديم طلبك.',
    icon: 'mdi-swap-horizontal',
    actions: [{ label: 'تتبع طلبك', to: '/track' }, { label: 'الأسئلة الشائعة', to: '/customer-care' }],
    points: [],
  },
  warranty: {
    title: 'الضمان والصيانة',
    intro: 'تختلف مدة الضمان والتغطية بحسب المنتج والوكيل المصنّع.',
    icon: 'mdi-shield-check-outline',
    actions: [{ label: 'المنتجات', to: '/category/all' }, { label: 'خدمة العملاء', to: '/customer-care' }],
    points: ['راجع بطاقة الضمان المرفقة مع المنتج.', 'احتفظ بالفاتورة لإثبات تاريخ الشراء.', 'يُحدَّد مركز الصيانة بحسب العلامة التجارية ونوع المنتج.'],
  },
  catalogue: {
    title: 'الكتالوجات والعروض',
    intro: 'مجموعة العروض التي ظهرت في الصفحة المرجعية المحفوظة.',
    icon: 'mdi-book-open-page-variant-outline',
    actions: [{ label: 'جميع المنتجات', to: '/category/all' }],
    points: [],
  },
  installments: {
    title: 'خيارات التقسيط',
    intro: 'تختلف أهلية التقسيط والمدة والحد الأدنى بحسب مزود الخدمة والمنتج.',
    icon: 'mdi-credit-card-clock-outline',
    actions: [{ label: 'تصفح العروض', to: '/category/all?collection=عروض الأسبوع' }, { label: 'الأسئلة الشائعة', to: '/customer-care' }],
    points: ['تعرف على الشروط النهائية عند اختيار وسيلة الدفع.', 'لا تُعتمد خطة تقسيط قبل موافقة مزود التمويل.', 'تحتاج خيارات الدفع الإلكتروني إلى تفعيل بوابة دفع وحساب تاجر.'],
  },
  about: {
    title: 'عن مكتبة جرير',
    intro: 'مكتبة جرير — ليست مجرد مكتبة.',
    icon: 'mdi-book-open-page-variant-outline',
    actions: [{ label: 'تصفح الأقسام', to: '/category/all' }, { label: 'فروعنا', to: '/branches' }],
    points: ['كتب وأدوات مكتبية ومدرسية.', 'أجهزة إلكترونية وملحقات.', 'عروض وخدمات ما بعد البيع.'],
  },
}

const page = computed(() => pages[route.meta.infoPage] || pages.customerCare)

async function loadPageData(infoPage) {
  storeApi.getSettings().then(({ data }) => { storeSettings.value = data }).catch(() => {})
  if (infoPage === 'catalogue') {
    try {
      const { data } = await storeApi.getHeroBanners()
      const banners = data.results ?? data
      heroSlides.value = banners.map((b) => ({
        image: b.image_desktop || b.image_mobile || b.image,
        alt: b.title || 'عرض جرير',
        link: b.link_url || '/category/all',
      }))
    } catch {
      heroSlides.value = []
    }
  }
  if (infoPage !== 'branches') return
  branchesLoaded.value = false
  try {
    const { data } = await storeApi.getBranches()
    branches.value = data.results ?? data
  } catch {
    branches.value = []
  } finally {
    branchesLoaded.value = true
  }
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
    <section v-if="route.meta.infoPage === 'branches'" class="branch-section" aria-live="polite">
      <!-- Search and City Filter Bar -->
      <div class="jarir-card bg-white pa-4 mb-4 border d-flex flex-column flex-sm-row gap-3">
        <v-select
          v-model="branchCityFilter"
          :items="branchCities"
          density="compact"
          variant="outlined"
          label="المدينة"
          hide-details
          class="flex-1"
        />
        <v-text-field
          v-model="branchSearchText"
          density="compact"
          variant="outlined"
          placeholder="ابحث عن فرع، حي، أو شارع..."
          prepend-inner-icon="mdi-magnify"
          hide-details
          clearable
          class="flex-1"
        />
      </div>

      <div v-if="!branchesLoaded" class="branch-loading"><v-progress-circular indeterminate color="primary" /></div>
      <div v-else-if="filteredBranches.length" class="branch-grid">
        <article v-for="branch in filteredBranches" :key="branch.id" class="branch-card jarir-card bg-white">
          <span class="branch-city font-weight-bold"><v-icon size="17">mdi-map-marker</v-icon>{{ branch.city }}</span>
          <h2 class="text-subtitle-1 font-weight-black text-navy">{{ branch.name }}</h2>
          <p><v-icon size="17">mdi-map-outline</v-icon>{{ branch.address }}</p>
          <p v-if="branch.opening_hours"><v-icon size="17">mdi-clock-outline</v-icon>{{ branch.opening_hours }}</p>
          <p v-if="branch.phone"><v-icon size="17">mdi-phone-outline</v-icon><a :href="`tel:${branch.phone}`" dir="ltr">{{ branch.phone }}</a></p>
          <a v-if="branch.map_url" class="branch-map font-weight-bold" :href="branch.map_url" target="_blank" rel="noopener noreferrer">افتح الموقع على خرائط Google <v-icon size="16">mdi-open-in-new</v-icon></a>
        </article>
      </div>
      <v-alert v-else type="info" variant="tonal">
        لا توجد معارض مطابقة للمدينة أو كلمة البحث المختارة.
      </v-alert>
    </section>
    <section v-if="route.meta.infoPage === 'returns'" class="policy-panel">
      {{ storeSettings?.return_policy || 'لم يضف المتجر سياسة الإرجاع بعد. تواصل مع خدمة العملاء قبل إعادة المنتج.' }}
    </section>
    <section v-if="route.meta.infoPage === 'customerCare' && whatsappUrl" class="contact-panel">
      <span><v-icon>mdi-whatsapp</v-icon> تواصل معنا عبر واتساب</span>
      <a :href="whatsappUrl" target="_blank" rel="noopener noreferrer">بدء محادثة <v-icon size="16">mdi-open-in-new</v-icon></a>
    </section>
    <div v-if="page.actions.length" class="info-actions">
      <router-link v-for="action in page.actions" :key="action.label" :to="action.to">{{ action.label }} <v-icon size="16">mdi-arrow-left</v-icon></router-link>
    </div>
    <section v-if="route.meta.infoPage === 'catalogue'" class="catalogue-grid">
      <router-link v-for="slide in heroSlides" :key="slide.image" :to="slide.link || '/category/all'" class="catalogue-item">
        <img :src="slide.image" :alt="slide.alt || 'عرض جرير'" loading="lazy" />
        <span>{{ slide.alt || 'تسوق العرض' }}</span>
      </router-link>
    </section>
  </main>
</template>

<style scoped>
.info-page { min-height: 60vh; padding-top: 20px; }
.breadcrumbs { display: flex; align-items: center; gap: 7px; margin-bottom: 25px; color: #788397; font-size: 13px; }
.breadcrumbs a { color: #374151; text-decoration: none; }
.info-heading { display: flex; align-items: center; gap: 17px; padding: 24px; border: 1px solid #e3e6eb; background: #fafafa; }
.info-icon { width: 58px; height: 58px; display: grid; place-items: center; color: var(--jarir-red); background: #fff; }
.info-heading h1 { margin: 0 0 6px; font-size: 24px; }
.info-heading p { margin: 0; color: #647084; line-height: 1.7; }
.info-points { display: grid; gap: 10px; margin-top: 22px; }
.info-points article { display: flex; align-items: flex-start; gap: 14px; padding: 16px 18px; border: 1px solid #e6e8ec; }
.info-points article > span { color: var(--jarir-red); font-weight: 700; }
.info-points p { margin: 0; color: #374151; line-height: 1.7; }
.info-actions { display: flex; flex-wrap: wrap; gap: 10px; margin: 22px 0; }
.info-actions a { display: inline-flex; align-items: center; gap: 7px; padding: 10px 15px; border: 1px solid #d8dde5; color: #303946; text-decoration: none; }
.info-actions a:hover { border-color: var(--jarir-red); color: var(--jarir-red); }
.branch-section { margin: 22px 0 30px; }
.branch-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.branch-card { padding: 18px; border: 1px solid #e3e6eb; }
.branch-city { display: inline-flex; align-items: center; gap: 5px; color: var(--jarir-red); font-size: 13px; }
.branch-card h2 { margin: 10px 0; font-size: 17px; }
.branch-card p { display: flex; align-items: flex-start; gap: 8px; color: #5f6b7b; font-size: 13px; line-height: 1.7; }
.branch-card p .v-icon { flex: 0 0 auto; color: #788397; }
.branch-card p a { color: inherit; text-decoration: none; }
.branch-map { display: inline-flex; align-items: center; gap: 6px; margin-top: 4px; color: var(--jarir-red); font-size: 13px; text-decoration: none; }
.branch-loading { min-height: 110px; display: grid; place-items: center; }
.policy-panel { margin: 20px 0; padding: 20px; border: 1px solid #e3e6eb; color: #374151; line-height: 1.8; white-space: pre-line; }
.contact-panel { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 20px 0; padding: 16px 18px; border: 1px solid #e3e6eb; }
.contact-panel span, .contact-panel a { display: inline-flex; align-items: center; gap: 8px; }
.contact-panel span { color: #374151; }
.contact-panel span .v-icon { color: #128c5a; }
.contact-panel a { color: var(--jarir-red); text-decoration: none; }
.catalogue-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin: 22px 0 35px; }
.catalogue-item { border: 1px solid #e3e6eb; color: #374151; text-decoration: none; }
.catalogue-item img { display: block; width: 100%; aspect-ratio: 1.55; object-fit: cover; }
.catalogue-item span { display: block; padding: 10px; font-size: 13px; }
@media (max-width: 700px) { .info-heading { align-items: flex-start; padding: 17px; } .info-heading h1 { font-size: 20px; } .catalogue-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; } .branch-grid { grid-template-columns: 1fr; } }
</style>
