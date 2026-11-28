<script setup lang="ts">
import type { NuxtError } from '#app'

const props = defineProps<{
  error: NuxtError
}>()

const statusCode = computed(() => props.error?.statusCode || 404)

useSeoMeta({
  title: () => `${statusCode.value} — الصفحة غير موجودة | رَوْنَق`,
  robots: 'noindex, nofollow',
})

function goHome() {
  void clearError({ redirect: '/' })
}

function goCatalog() {
  void clearError({ redirect: '/category/all' })
}
</script>

<template>
  <NuxtLayout name="default">
    <div class="site-container py-12 text-center not-found-page">
      <div class="not-found-card py-10 px-6">
        <div class="not-found-badge mb-4">
          <span class="error-code">{{ statusCode }}</span>
        </div>
        <h1 class="page-title mb-3">
          {{ statusCode === 404 ? 'الصفحة غير موجودة' : 'حدث خطأ غير متوقع' }}
        </h1>
        <p class="page-subtitle mb-8">
          {{ error?.statusMessage || 'عذراً، الصفحة التي تبحث عنها قد تكون حُذفت، أو تغيّر اسمها، أو غير متاحة مؤقتاً.' }}
        </p>

        <div class="action-buttons d-flex justify-center ga-4 flex-wrap">
          <v-btn
            color="#181818"
            size="large"
            class="text-white font-weight-bold px-8 jarir-btn"
            elevation="0"
            @click="goHome"
          >
            <v-icon start icon="mdi-home" />
            العودة للرئيسية
          </v-btn>

          <v-btn
            variant="outlined"
            color="#9E1F63"
            size="large"
            class="font-weight-bold px-6 jarir-btn-outline"
            @click="goCatalog"
          >
            <v-icon start icon="mdi-view-grid-outline" />
            تصفح جميع المنتجات
          </v-btn>
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<style scoped>
.not-found-page {
  max-width: 680px;
  margin: 0 auto;
}

.not-found-card {
  background: #ffffff;
  border: 1px solid var(--jarir-border);
  border-radius: var(--jarir-radius-md);
}

.not-found-badge {
  display: inline-block;
  background: var(--midad-primary-light);
  color: var(--midad-primary);
  padding: 6px 20px;
  border-radius: 40px;
  border: 1px solid var(--midad-primary-border);
}

.error-code {
  font-size: 2.2rem;
  font-weight: 900;
  letter-spacing: 2px;
}

.page-title {
  font-size: 1.6rem;
  font-weight: 800;
  color: var(--midad-text);
}

.page-subtitle {
  font-size: 0.98rem;
  color: var(--midad-text-secondary);
  max-width: 480px;
  margin: 0 auto;
  line-height: 1.6;
}

.jarir-btn {
  border-radius: var(--jarir-radius-md);
  background-color: var(--midad-primary) !important;
}

.jarir-btn-outline {
  border-radius: var(--jarir-radius-md);
  border-color: var(--jarir-border) !important;
}
</style>
