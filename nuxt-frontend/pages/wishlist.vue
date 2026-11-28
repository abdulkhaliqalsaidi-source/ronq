<script setup lang="ts">
import ProductGrid from '~/components/catalog/ProductGrid.vue'
import { useWishlistStore } from '~/stores/wishlist'

const wishlist = useWishlistStore()

useSeoMeta({
  title: 'قائمة الرغبات — رَوْنَق للجمال',
  robots: 'noindex, follow',
})
</script>

<template>
  <main class="site-container wishlist-page">
    <nav class="breadcrumbs"><NuxtLink to="/">الرئيسية</NuxtLink><v-icon size="15">mdi-chevron-left</v-icon><span>قائمة الرغبات</span></nav>
    <div class="page-heading"><div><h1>قائمة الرغبات</h1><p>{{ wishlist.count }} منتج محفوظ</p></div><NuxtLink to="/category/all">متابعة التصفح</NuxtLink></div>
    <ProductGrid v-if="wishlist.items.length" :products="wishlist.items" />
    <v-empty-state v-else icon="mdi-heart-outline" title="قائمة الرغبات فارغة" text="احفظ المنتجات التي تريد الرجوع إليها لاحقاً.">
      <template #actions><v-btn color="primary" to="/category/all">تصفح المنتجات</v-btn></template>
    </v-empty-state>
  </main>
</template>

<style scoped>
.wishlist-page { min-height: 60vh; padding-top: 20px; }
.breadcrumbs { display: flex; align-items: center; gap: 7px; margin-bottom: 20px; color: var(--jarir-text-muted); font-size: 13px; }
.breadcrumbs a { color: var(--midad-text); text-decoration: none; }
.page-heading { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
.page-heading h1 { margin: 0; font-size: 25px; color: var(--midad-text); }
.page-heading p { margin: 5px 0 0; color: var(--jarir-text-muted); font-size: 13px; }
.page-heading a { color: var(--midad-primary); text-decoration: none; font-weight: 700; }
</style>
