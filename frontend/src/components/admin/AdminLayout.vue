<template>
  <div class="admin-shell">
    <v-navigation-drawer
      v-model="drawer"
      location="right"
      width="268"
      color="#0D2240"
      theme="dark"
      class="admin-sidebar"
    >
      <div class="pa-4 d-flex align-center ga-3 border-b border-opacity-25">
        <img :src="storeLogo" :alt="storeName" height="34" style="max-width: 110px; object-fit: contain;" />
        <div>
          <div class="text-subtitle-1 font-weight-black text-white lh-1">{{ storeName }}</div>
          <div class="text-caption text-cyan-lighten-2">لوحة تحكم المتجر</div>
        </div>
      </div>

      <v-list nav density="comfortable" class="pa-3">
        <v-list-subheader class="text-grey-lighten-1 text-caption font-weight-bold">
          الإدارة الرئيسية
        </v-list-subheader>

        <v-list-item
          v-for="item in activeNavItems"
          :key="item.to"
          :to="item.to"
          :exact="item.exact"
          :prepend-icon="item.icon"
          :title="item.title"
          rounded="lg"
          active-color="#0096C7"
          class="mb-1"
        />
      </v-list>

      <template #append>
        <div class="pa-3 border-t border-opacity-25">
          <v-btn
            block
            variant="tonal"
            color="cyan-lighten-2"
            prepend-icon="mdi-store-outline"
            to="/"
            target="_blank"
            class="font-weight-bold"
          >
            معاينة المتجر
          </v-btn>
        </div>
      </template>
    </v-navigation-drawer>

    <v-app-bar flat color="white" border="b" height="64">
      <v-app-bar-nav-icon @click="drawer = !drawer" />

      <v-toolbar-title class="text-subtitle-1 font-weight-black text-navy">
        {{ pageTitle }}
      </v-toolbar-title>

      <v-spacer />

      <div class="d-flex align-center ga-3 pe-4">
        <div class="text-end d-none d-sm-block">
          <div class="text-body-2 font-weight-bold text-navy">
            {{ adminAuth.user?.username }}
          </div>
          <div class="text-caption text-grey-darken-1">
            {{ adminAuth.user?.is_superuser ? 'مدير عام (Superuser)' : (adminAuth.roles[0] || 'موظف إدارة') }}
          </div>
        </div>

        <v-btn
          variant="outlined"
          color="error"
          size="small"
          prepend-icon="mdi-logout"
          @click="handleLogout"
        >
          خروج
        </v-btn>
      </div>
    </v-app-bar>

    <v-main class="admin-main bg-grey-lighten-4">
      <div class="pa-4 pa-md-6 admin-content-container">
        <router-view />
      </div>
    </v-main>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useDisplay } from 'vuetify'
import { useAdminAuthStore } from '@/stores/adminAuth'
import { useCatalogStore } from '@/stores/catalog'

const route = useRoute()
const router = useRouter()
const { lgAndUp } = useDisplay()
const adminAuth = useAdminAuthStore()
const catalogStore = useCatalogStore()

const storeName = computed(() => catalogStore.storeSettings?.store_name || 'مِداد')
const storeLogo = computed(() => catalogStore.storeSettings?.logo || '/assets/midad/logo-mark.svg')
const sidebarColor = computed(() => catalogStore.storeSettings?.primary_color || '#0D2240')

onMounted(() => {
  catalogStore.fetchStoreSettings()
})

const drawer = ref(lgAndUp.value)

const pageTitle = computed(() => route.meta.adminTitle || 'لوحة التحكم')

const activeNavItems = [
  { title: 'النظرة العامة', icon: 'mdi-view-dashboard-outline', to: '/dashboard', exact: true },
  { title: 'المنتجات والأقسام', icon: 'mdi-package-variant-closed', to: '/dashboard/catalog', exact: false },
  { title: 'الطلبات والمدفوعات', icon: 'mdi-receipt-text-outline', to: '/dashboard/orders', exact: false },
  { title: 'العملاء والتسويق', icon: 'mdi-account-group-outline', to: '/dashboard/marketing', exact: false },
  { title: 'الخدمات (B2B / صيانة)', icon: 'mdi-wrench-outline', to: '/dashboard/services', exact: false },
  { title: 'الإشعارات والقوالب', icon: 'mdi-bell-cog-outline', to: '/dashboard/notifications', exact: false },
  { title: 'إعدادات المتجر والهوية', icon: 'mdi-cog-outline', to: '/dashboard/settings', exact: false },
  { title: 'المحتوى والبانرات (CMS)', icon: 'mdi-view-carousel-outline', to: '/dashboard/cms', exact: false },
  { title: 'سجل التدقيق والعمليات', icon: 'mdi-history', to: '/dashboard/audit-logs', exact: false },
]

function handleLogout() {
  adminAuth.logout()
  router.push('/dashboard/login')
}
</script>

<style scoped>
.admin-main {
  min-height: 100vh;
}
.admin-content-container {
  max-width: 1360px;
  margin-inline: auto;
}
.text-navy {
  color: #0D2240;
}
.lh-1 {
  line-height: 1.2;
}
</style>

