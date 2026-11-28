<script setup>
import { computed, ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { storeApi } from '@/api'
import { usePageSeo } from '@/composables/usePageSeo'

const route = useRoute()
const { locale } = useI18n()
const isArabic = computed(() => locale.value === 'ar')

const page = ref(null)
const loading = shallowRef(false)
const notFound = shallowRef(false)

usePageSeo()

async function loadPage(slug) {
  loading.value = true
  notFound.value = false
  try {
    const { data } = await storeApi.getStaticPage(slug)
    page.value = data
  } catch {
    notFound.value = true
  } finally {
    loading.value = false
  }
}

watch(() => route.params.slug, (slug) => {
  if (slug) loadPage(String(slug))
}, { immediate: true })
</script>

<template>
  <main class="site-container py-8" style="min-height: 60vh; max-width: 900px;">
    <v-skeleton-loader v-if="loading" type="article" />
    <v-alert v-else-if="notFound || !page" type="warning" variant="tonal">
      لم يتم العثور على الصفحة المطلوبة.
      <router-link to="/" class="ms-2">العودة للرئيسية</router-link>
    </v-alert>
    <article v-else class="jarir-card bg-white pa-6">
      <nav class="breadcrumbs d-flex align-center gap-1 text-caption text-grey-darken-1 mb-4" aria-label="مسار التصفح">
        <router-link to="/" class="text-decoration-none text-grey-darken-1">{{ $t('nav.home') }}</router-link>
        <v-icon size="14">{{ isArabic ? 'mdi-chevron-left' : 'mdi-chevron-right' }}</v-icon>
        <span class="text-navy font-weight-bold">{{ (!isArabic && page.title_en) ? page.title_en : page.title }}</span>
      </nav>
      <h1 class="text-h4 font-weight-black text-navy mb-4">{{ (!isArabic && page.title_en) ? page.title_en : page.title }}</h1>
      <div class="text-body-1 text-grey-darken-3" style="white-space: pre-line; line-height: 1.9;">
        {{ (!isArabic && page.content_en) ? page.content_en : page.content }}
      </div>
    </article>
  </main>
</template>

<style scoped>
.text-navy { color: var(--midad-text); }
</style>
