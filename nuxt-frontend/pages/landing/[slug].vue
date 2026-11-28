<script setup lang="ts">
import { computed } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { storeApi } from '~/composables/useApi'
import { usePageSeo } from '~/composables/usePageSeo'

const route = useRoute()
const { isArabic } = useAppLocale()
const slug = computed(() => String(route.params.slug || ''))

const { data: page, pending, error } = await useAsyncData(
  () => `landing-page:${slug.value}`,
  async () => {
    if (!slug.value) return null
    const { data } = await storeApi.getStaticPage(slug.value)
    return data
  },
  { watch: [slug] }
)

if (!pending.value && error.value) {
  setResponseStatus(404)
}

const { refreshSeo } = usePageSeo(() => {
  if (!page.value) {
    return { title: 'الصفحة غير موجودة — رَوْنَق للجمال', robots: 'noindex, nofollow' }
  }
  const title = !isArabic.value && page.value.title_en ? page.value.title_en : page.value.title
  return {
    title: page.value.meta_title || `${title} | رَوْنَق`,
    description: page.value.meta_description || String(page.value.content || '').slice(0, 160),
    canonical: page.value.canonical_url || undefined,
    robots: page.value.robots_directive || 'index, follow',
  }
})

await useAsyncData(() => `seo-landing-page:${slug.value}`, () => refreshSeo(), { watch: [slug] })
</script>

<template>
  <main class="site-container py-8" style="min-height: 60vh; max-width: 960px;">
    <v-skeleton-loader v-if="pending" type="article" />
    <v-alert v-else-if="error || !page" type="warning" variant="tonal">
      لم يتم العثور على صفحة الهبوط المطلوبة.
      <NuxtLink to="/" class="ms-2">العودة للرئيسية</NuxtLink>
    </v-alert>
    <article v-else class="jarir-card bg-white pa-6 pa-md-8">
      <nav class="breadcrumbs d-flex align-center ga-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
        <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</NuxtLink>
        <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        <span class="text-navy font-weight-bold">{{ (!isArabic && page.title_en) ? page.title_en : page.title }}</span>
      </nav>
      <h1 class="text-h4 font-weight-black text-navy mb-4">{{ (!isArabic && page.title_en) ? page.title_en : page.title }}</h1>
      <div class="text-body-1 text-grey-darken-3 mb-6" style="white-space: pre-line; line-height: 1.9;">
        {{ (!isArabic && page.content_en) ? page.content_en : page.content }}
      </div>
      <div class="d-flex flex-wrap ga-3">
        <v-btn color="#9E1F63" class="text-white font-weight-bold" to="/category/all">تصفح المنتجات والعروض</v-btn>
        <v-btn variant="outlined" color="#181818" to="/compare">مقارنة الأسعار</v-btn>
      </div>
    </article>
  </main>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
</style>
