<template>
  <v-main class="admin-login-page d-flex align-center justify-center pa-4">
    <v-card max-width="430" width="100%" rounded="lg" elevation="2" class="pa-6 pa-sm-8 border">
      <div class="text-center mb-6">
        <img src="/assets/midad/logo.svg" alt="رَوْنَق" height="48" style="max-width: 100%; width: auto;" class="mb-3" />
        <h1 class="text-h5 font-weight-black text-navy mb-1">لوحة تحكم المتجر</h1>
        <p class="text-body-2 text-grey-darken-1 mb-0">
          سجّل الدخول بحساب الإدارة لإدارة المنتجات والإعدادات
        </p>
      </div>

      <v-alert
        v-if="errorMessage"
        type="error"
        variant="tonal"
        density="compact"
        class="mb-4"
      >
        {{ errorMessage }}
      </v-alert>

      <v-form @submit.prevent="submitLogin">
        <v-text-field
          v-model.trim="username"
          label="اسم المستخدم"
          prepend-inner-icon="mdi-account-outline"
          variant="outlined"
          density="comfortable"
          autocomplete="username"
          required
          class="mb-3"
        />

        <v-text-field
          v-model="password"
          :type="showPassword ? 'text' : 'password'"
          label="كلمة المرور"
          prepend-inner-icon="mdi-lock-outline"
          :append-inner-icon="showPassword ? 'mdi-eye-off-outline' : 'mdi-eye-outline'"
          @click:append-inner="showPassword = !showPassword"
          variant="outlined"
          density="comfortable"
          autocomplete="current-password"
          required
          class="mb-5"
        />

        <v-btn
          type="submit"
          block
          size="large"
          color="#4A1942"
          class="text-white font-weight-bold"
          :loading="adminAuth.loading"
        >
          دخول إلى لوحة التحكم
        </v-btn>
      </v-form>

      <div class="text-center mt-5">
        <NuxtLink to="/" class="text-caption text-decoration-none text-grey-darken-1 d-inline-flex align-center py-2 px-3">
          العودة إلى واجهة المتجر
        </NuxtLink>
      </div>
    </v-card>
  </v-main>
</template>

<script setup>
definePageMeta({ layout: 'blank', middleware: 'admin-auth' })
useSeoMeta({ title: 'تسجيل دخول الإدارة — رَوْنَق', robots: 'noindex, nofollow' })
import { shallowRef } from 'vue'
import { useAdminAuthStore } from '~/stores/adminAuth'

const route = useRoute()
const router = useRouter()
const adminAuth = useAdminAuthStore()

const username = shallowRef('')
const password = shallowRef('')
const showPassword = shallowRef(false)
const errorMessage = shallowRef('')

async function submitLogin() {
  if (!username.value || !password.value) {
    errorMessage.value = 'يرجى إدخال اسم المستخدم وكلمة المرور.'
    return
  }
  errorMessage.value = ''
  try {
    await adminAuth.login(username.value, password.value)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/dashboard'
    router.replace(redirect)
  } catch (err) {
    errorMessage.value = err.userMessage || 'تعذر تسجيل الدخول.'
  }
}
</script>

<style scoped>
.admin-login-page {
  min-height: 100vh;
  background: linear-gradient(135deg, #FAF7F5 0%, #FDF0F8 100%);
}
.text-navy {
  color: var(--midad-primary, #4A1942);
}
</style>
