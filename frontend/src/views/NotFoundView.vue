<template>
  <div class="site-container py-12 text-center not-found-page">
    <div class="not-found-card py-10 px-6">
      <div class="not-found-badge mb-4">
        <span class="error-code">404</span>
      </div>
      <h1 class="page-title mb-3">الصفحة غير موجودة</h1>
      <p class="page-subtitle mb-8">
        عذراً، الصفحة التي تبحث عنها قد تكون حُذفت، أو تغيّر اسمها، أو غير متاحة مؤقتاً.
      </p>

      <div class="action-buttons d-flex justify-center gap-4 flex-wrap">
        <v-btn
          color="#D4070E"
          size="large"
          class="text-white font-weight-bold px-8 jarir-btn"
          to="/"
          elevation="0"
        >
          <v-icon start icon="mdi-home" />
          العودة للرئيسية
        </v-btn>

        <v-btn
          variant="outlined"
          color="#1A2330"
          size="large"
          class="font-weight-bold px-6 jarir-btn-outline"
          to="/category/all"
        >
          <v-icon start icon="mdi-view-grid-outline" />
          تصفح جميع المنتجات
        </v-btn>
      </div>
    </div>
  </div>
</template>

<script setup>
// 404 Not Found Page for Jarir Bookstore
</script>

<style scoped>
.not-found-page {
  max-width: 680px;
  margin: 0 auto;
}

.not-found-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 4px;
}

.not-found-badge {
  display: inline-block;
  background: #fef2f2;
  color: #D4070E;
  padding: 6px 20px;
  border-radius: 40px;
  border: 1px solid #fee2e2;
}

.error-code {
  font-size: 2.2rem;
  font-weight: 900;
  letter-spacing: 2px;
}

.page-title {
  font-size: 1.6rem;
  font-weight: 800;
  color: #1A2330;
}

.page-subtitle {
  font-size: 0.98rem;
  color: #6b7280;
  max-width: 480px;
  margin: 0 auto;
  line-height: 1.6;
}

.jarir-btn {
  border-radius: 4px;
  background-color: #D4070E !important;
}

.jarir-btn-outline {
  border-radius: 4px;
  border-color: #d1d5db !important;
}
</style>
