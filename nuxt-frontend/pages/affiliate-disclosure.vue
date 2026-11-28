<script setup lang="ts">
import { usePageSeo } from '~/composables/usePageSeo'

const { refreshSeo } = usePageSeo(() => ({
  title: 'الإفصاح عن روابط العمولة — رَوْنَق',
  description: 'توضيح سياسة الإفصاح عن روابط التسويق بالعمولة والأسعار عبر متاجر الجمال الشريكة في منصة رَوْنَق.',
}))

await useAsyncData('seo-affiliate-disclosure', () => refreshSeo())
</script>

<template>
  <main class="site-container disclosure-page py-8">
    <v-card class="pa-5 pa-md-8 mx-auto" max-width="820" rounded="lg" elevation="0">
      <v-icon color="primary" size="34" class="mb-3">mdi-information-outline</v-icon>
      <h1 class="text-h5 font-weight-black mb-4">{{ $t('affiliate.learnMore') }}</h1>
      <p class="text-body-1 line-height-relaxed">{{ $t('affiliate.disclosure') }}</p>
      <p class="text-body-2 line-height-relaxed mb-0">{{ $t('affiliate.priceDisclaimer') }}</p>
      <NuxtLink to="/" class="d-inline-block mt-6">{{ $t('nav.home') }}</NuxtLink>
    </v-card>
  </main>
</template>

<style scoped>
.disclosure-page { min-height: 55vh; }
.line-height-relaxed { line-height: 1.8; }
</style>
