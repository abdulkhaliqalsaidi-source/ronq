<script setup lang="ts">
import { computed } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { blogApi } from '~/composables/useApi'
import { usePageSeo } from '~/composables/usePageSeo'

const route = useRoute()
const { isArabic } = useAppLocale()
const config = useRuntimeConfig()
const slug = computed(() => String(route.params.slug || ''))

const { data: article, pending: loading, error: fetchError } = await useAsyncData(
  () => `blog-article-ssr:${slug.value}`,
  async () => {
    if (!slug.value) return null
    const { data } = await blogApi.detail(slug.value)
    return data
  },
  { watch: [slug] }
)

if (!loading.value && (!article.value || fetchError.value)) {
  setResponseStatus(404)
}

const displayTitle = computed(() => (!isArabic.value && article.value?.title_en) ? article.value.title_en : (article.value?.title || ''))
const displayContent = computed(() => (!isArabic.value && article.value?.content_en) ? article.value.content_en : (article.value?.content || ''))

const articleSchemas = computed(() => {
  const art = article.value
  if (!art) return []
  const siteUrl = String(config.public.siteUrl || '').replace(/\/$/, '')
  return [
    {
      '@context': 'https://schema.org',
      '@type': 'BlogPosting',
      headline: displayTitle.value,
      description: art.seo_description || art.excerpt || displayTitle.value,
      image: art.featured_image || undefined,
      datePublished: art.published_at || undefined,
      author: art.author_name ? { '@type': 'Person', name: art.author_name } : undefined,
      mainEntityOfPage: art.canonical_url || `${siteUrl}${route.path}`,
    },
  ]
})

const { refreshSeo } = usePageSeo(() => {
  const art = article.value
  if (!art) return { title: 'المقال غير موجود — رَوْنَق', robots: 'noindex, nofollow' }
  return {
    title: art.seo_title || `${displayTitle.value} | مدونة رَوْنَق`,
    description: art.seo_description || art.excerpt || String(displayContent.value).slice(0, 160),
    robots: art.robots_directive || 'index, follow',
    canonical: art.canonical_url || undefined,
    og_type: 'article',
    og_image: art.featured_image || undefined,
    schemas: articleSchemas.value,
  }
})

await useAsyncData(() => `blog-article-meta:${slug.value}`, () => refreshSeo(), { watch: [slug] })
</script>

<template>
  <main class="site-container blog-article-page py-6">
    <div v-if="loading && !article">
      <v-skeleton-loader type="image, article" />
    </div>

    <v-alert v-else-if="fetchError || !article" type="warning" variant="tonal">
      تعذر العثور على المقال المطلوب.
      <NuxtLink to="/blog" class="ms-2">العودة للمقالات</NuxtLink>
    </v-alert>

    <article v-else class="mx-auto" style="max-width: 860px;">
      <nav class="breadcrumbs d-flex flex-wrap align-center ga-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
        <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</NuxtLink>
        <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        <NuxtLink to="/blog" class="text-decoration-none text-grey-darken-1">{{ $t('nav.blog') }}</NuxtLink>
        <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        <span class="text-navy font-weight-bold">{{ displayTitle }}</span>
      </nav>

      <header class="mb-6">
        <div class="d-flex flex-wrap align-center ga-3 text-caption text-grey mb-2">
          <NuxtLink v-if="article.category_slug" :to="`/category/${article.category_slug}`" class="text-jarir-red font-weight-bold text-decoration-none">
            {{ article.category_name }}
          </NuxtLink>
          <span>•</span>
          <span>{{ article.author_name }}</span>
          <span v-if="article.published_at">• {{ new Date(article.published_at).toLocaleDateString('ar-SA') }}</span>
        </div>
        <h1 class="text-h4 font-weight-black text-navy mb-3">{{ displayTitle }}</h1>
        <p v-if="article.excerpt" class="text-body-1 text-grey-darken-1 mb-0">{{ article.excerpt }}</p>
      </header>

      <div v-if="article.featured_image" class="article-hero jarir-card overflow-hidden mb-6">
        <img :src="article.featured_image" :alt="article.featured_image_alt || displayTitle" class="w-100" style="max-height: 420px; object-fit: cover; display: block;" />
      </div>

      <v-alert v-if="article.has_affiliate_disclosure" type="info" variant="tonal" density="compact" class="mb-6">
        {{ $t('affiliate.disclosure') }}
        <NuxtLink to="/affiliate-disclosure" class="ms-2 font-weight-bold">{{ $t('affiliate.learnMore') }}</NuxtLink>
      </v-alert>

      <div class="jarir-card bg-white pa-6 mb-8 article-prose">
        <p style="white-space: pre-line; line-height: 1.9;">{{ displayContent }}</p>
      </div>

      <section v-if="article.related_products_summary?.length" class="jarir-card bg-white pa-5 mb-6">
        <h2 class="text-h6 font-weight-black text-navy mb-3">المنتجات المرتبطة للمقارنة</h2>
        <div class="d-flex flex-wrap ga-2">
          <v-btn
            v-for="prod in article.related_products_summary"
            :key="prod.id"
            :to="`/product/${prod.slug}`"
            variant="outlined"
            color="#9E1F63"
            size="small"
          >
            {{ prod.name }}
          </v-btn>
        </div>
      </section>

      <section v-if="article.faqs?.length" class="jarir-card bg-white pa-5 mb-6">
        <h2 class="text-h6 font-weight-black text-navy mb-3">الأسئلة الشائعة</h2>
        <div v-for="(faq, idx) in article.faqs" :key="idx" class="mb-3 pb-3 border-b">
          <h3 class="text-subtitle-2 font-weight-bold text-navy mb-1">{{ faq.question }}</h3>
          <p class="text-body-2 text-grey-darken-2 mb-0">{{ faq.answer }}</p>
        </div>
      </section>
    </article>
  </main>
</template>

<style scoped>
.blog-article-page { min-height: 60vh; }
.text-navy { color: var(--midad-text); }
</style>
