<script setup lang="ts">
import { computed, shallowRef } from 'vue'
import { useAppLocale } from '~/composables/useAppLocale'
import { blogApi } from '~/composables/useApi'
import { usePageSeo } from '~/composables/usePageSeo'
import type { BlogArticle } from '~/types/catalog'
import type { PaginatedResponse } from '~/types/admin'

const { isArabic } = useAppLocale()
const search = shallowRef('')

const { refreshSeo } = usePageSeo(() => ({
  title: 'مجلة وأدلة الشراء — رَوْنَق للجمال',
  description: 'مقالات إرشادية ومراجعات تساعدكِ على مقارنة منتجات العناية والجمال والعطور بوضوح.',
}))

const { data: articlesData, pending: loading, error: fetchError, refresh } = await useAsyncData(
  'blog-list-ssr',
  async () => {
    const [, listRes] = await Promise.allSettled([
      refreshSeo(),
      blogApi.list({ search: search.value || undefined }),
    ])
    if (listRes.status === 'fulfilled') {
      const raw = listRes.value.data as BlogArticle[] | PaginatedResponse<BlogArticle>
      return Array.isArray(raw) ? raw : raw.results || []
    }
    throw new Error('تعذر تحميل المقالات حالياً.')
  }
)

const articles = computed<BlogArticle[]>(() => articlesData.value || [])
const errorMessage = computed(() => (fetchError.value ? 'تعذر تحميل المقالات حالياً.' : ''))

function formatDate(iso?: string | null): string {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString(isArabic.value ? 'ar-SA' : 'en-US', { dateStyle: 'medium' })
}
</script>

<template>
  <main class="site-container blog-list-page py-6">
    <nav class="breadcrumbs d-flex align-center ga-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
      <NuxtLink to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</NuxtLink>
      <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
      <span class="text-navy font-weight-bold">{{ $t('nav.blog') }}</span>
    </nav>

    <header class="d-flex flex-wrap justify-space-between align-center ga-4 pb-4 mb-6 border-b">
      <div>
        <h1 class="text-h5 font-weight-black text-navy mb-1">مجلة وأدلة الشراء — رَوْنَق</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          مقالات إرشادية ومراجعات تساعدكِ على مقارنة منتجات العناية والجمال والعطور بوضوح.
        </p>
      </div>
      <v-text-field
        v-model="search"
        placeholder="ابحثي في المقالات..."
        prepend-inner-icon="mdi-magnify"
        variant="outlined"
        density="compact"
        hide-details
        clearable
        style="min-width: 240px; max-width: 320px;"
        @keyup.enter="refresh()"
        @click:clear="search = ''; refresh()"
      />
    </header>

    <v-alert v-if="errorMessage" type="error" variant="tonal" class="mb-4">{{ errorMessage }}</v-alert>

    <div v-if="loading && !articles.length" class="articles-grid">
      <v-skeleton-loader v-for="n in 6" :key="n" type="card" />
    </div>

    <div v-else-if="!articles.length" class="jarir-card bg-white pa-8 text-center">
      <v-icon size="46" color="#9E1F63" class="mb-3">mdi-book-open-page-variant-outline</v-icon>
      <h2 class="text-h6 font-weight-bold text-navy mb-2">لا توجد مقالات منشورة حالياً</h2>
      <p class="text-body-2 text-grey-darken-1 mb-4">سيتم نشر أدلة الشراء والمقالات المساندة هنا عند نشرها من لوحة التحكم.</p>
      <NuxtLink to="/category/all" class="text-jarir-red font-weight-bold text-decoration-none">تصفح المنتجات</NuxtLink>
    </div>

    <div v-else class="articles-grid">
      <article v-for="art in articles" :key="art.id" class="article-card jarir-card bg-white overflow-hidden">
        <NuxtLink :to="`/blog/${art.slug}`" class="article-media">
          <img :src="art.featured_image || '/placeholder-product.svg'" :alt="art.featured_image_alt || art.title" loading="lazy" />
        </NuxtLink>
        <div class="pa-4 d-flex flex-column flex-grow-1">
          <div class="d-flex justify-space-between align-center text-caption text-grey mb-2">
            <span v-if="art.category_name" class="text-jarir-red font-weight-bold">{{ art.category_name }}</span>
            <span>{{ formatDate(art.published_at) }}</span>
          </div>
          <NuxtLink :to="`/blog/${art.slug}`" class="article-title text-subtitle-1 font-weight-black text-navy text-decoration-none mb-2">
            {{ !isArabic && art.title_en ? art.title_en : art.title }}
          </NuxtLink>
          <p class="text-caption text-grey-darken-1 mb-4 line-clamp-3">{{ art.excerpt }}</p>
          <NuxtLink :to="`/blog/${art.slug}`" class="mt-auto text-caption font-weight-bold text-jarir-red text-decoration-none">
            قراءة الدليل كاملاً
          </NuxtLink>
        </div>
      </article>
    </div>
  </main>
</template>

<style scoped>
.blog-list-page { min-height: 60vh; }
.text-navy { color: var(--midad-text); }
.articles-grid { display: grid; grid-template-columns: 1fr; gap: 20px; }
@media (min-width: 768px) { .articles-grid { grid-template-columns: repeat(2, 1fr); } }
@media (min-width: 1100px) { .articles-grid { grid-template-columns: repeat(3, 1fr); } }
.article-card { display: flex; flex-direction: column; }
.article-media { display: block; height: 190px; background: #F7F7F7; overflow: hidden; }
.article-media img { width: 100%; height: 100%; object-fit: cover; display: block; }
.line-clamp-3 { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
</style>
