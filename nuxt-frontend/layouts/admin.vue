<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useDisplay } from 'vuetify'
import { useAdminAuthStore } from '~/stores/adminAuth'
import { useCatalogStore } from '~/stores/catalog'
import { useSeoAdmin } from '~/composables/useSeoAdmin'
import { seoAdminApi } from '~/composables/useAdminApi'
import type { SeoNotificationItem } from '~/types/seo'

const route = useRoute()
const router = useRouter()
const { lgAndUp } = useDisplay()
const adminAuth = useAdminAuthStore()
const catalogStore = useCatalogStore()
const {
  unreadCount: seoUnreadCount,
  criticalUnreadCount: seoCriticalCount,
  refreshNotificationBadge,
} = useSeoAdmin()

useSeoMeta({
  robots: 'noindex, nofollow',
})

const recentSeoNotifications = ref<SeoNotificationItem[]>([])

const storeName = computed(() => String(catalogStore.storeSettings?.store_name || 'رَوْنَق'))
const storeLogo = computed(() => String(catalogStore.storeSettings?.logo || '/assets/midad/logo-mark.svg'))
const sidebarColor = computed(() => String(catalogStore.storeSettings?.primary_color || '#4A1942'))

onMounted(() => {
  void catalogStore.fetchStoreSettings()
  void refreshNotificationBadge()
})

async function loadRecentNotifications() {
  try {
    const { data } = await seoAdminApi.notifications.list({ unread: 1, page_size: 6 })
    const raw = data as { results?: SeoNotificationItem[] } | SeoNotificationItem[]
    recentSeoNotifications.value = Array.isArray(raw) ? raw : raw.results || []
    await refreshNotificationBadge()
  } catch {
    recentSeoNotifications.value = []
  }
}

async function markAllSeoRead() {
  await seoAdminApi.notifications.markAllRead()
  recentSeoNotifications.value = []
  await refreshNotificationBadge()
}

function openSeoNotifications() {
  void router.push('/dashboard/seo?tab=notifications')
}

const drawer = ref(lgAndUp.value)
const pageTitle = computed(() => String(route.meta.adminTitle || 'لوحة التحكم'))

interface NavItem {
  title: string
  icon: string
  to: string
  exact: boolean
  permission?: string
}

const navItems: NavItem[] = [
  { title: 'النظرة العامة', icon: 'mdi-view-dashboard-outline', to: '/dashboard', exact: true },
  { title: 'المنتجات والأقسام', icon: 'mdi-package-variant-closed', to: '/dashboard/catalog', exact: false },
  { title: 'التسويق بالعمولة والروابط', icon: 'mdi-tag-multiple-outline', to: '/dashboard/affiliate', exact: false, permission: 'affiliate.view_affiliatestore' },
  { title: 'التقييمات والنشرة البريدية', icon: 'mdi-star-outline', to: '/dashboard/marketing', exact: false },
  { title: 'المحتوى والبانرات (CMS)', icon: 'mdi-view-carousel-outline', to: '/dashboard/cms', exact: false },
  { title: 'نظام إدارة وتحليل SEO', icon: 'mdi-search-web', to: '/dashboard/seo', exact: false },
  { title: 'الإشعارات والقوالب', icon: 'mdi-bell-cog-outline', to: '/dashboard/notifications', exact: false },
  { title: 'إعدادات المتجر والهوية', icon: 'mdi-cog-outline', to: '/dashboard/settings', exact: false },
  { title: 'سجل التدقيق والعمليات', icon: 'mdi-history', to: '/dashboard/audit-logs', exact: false },
]

const activeNavItems = computed(() =>
  navItems.filter((item) => !item.permission || adminAuth.hasPermission(item.permission))
)

function handleLogout() {
  adminAuth.logout()
  void router.push('/dashboard/login')
}
</script>

<template>
  <div class="admin-shell">
    <v-navigation-drawer
      v-model="drawer"
      location="start"
      width="268"
      :color="sidebarColor"
      theme="dark"
      class="admin-sidebar"
    >
      <div class="pa-4 d-flex align-center ga-3 border-b border-opacity-25">
        <img
          :src="storeLogo"
          :alt="storeName"
          height="34"
          style="max-width: 110px; object-fit: contain; background: #fff; border-radius: 6px; padding: 3px;"
        />
        <div>
          <div class="text-subtitle-1 font-weight-black text-white lh-1">{{ storeName }}</div>
          <div class="text-caption" style="color: #E3C996;">لوحة تحكم المتجر</div>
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
          active-color="#C9A96E"
          class="mb-1"
        />
      </v-list>

      <template #append>
        <div class="pa-3 border-t border-opacity-25">
          <v-btn
            block
            variant="tonal"
            color="#C9A96E"
            prepend-icon="mdi-store-outline"
            href="/"
            target="_blank"
            rel="noopener"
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
        <v-menu location="bottom end" max-width="380">
          <template #activator="{ props }">
            <v-btn
              v-bind="props"
              icon
              variant="text"
              aria-label="مركز إشعارات SEO"
              @click="loadRecentNotifications"
            >
              <v-badge
                :content="seoUnreadCount"
                :model-value="seoUnreadCount > 0"
                :color="seoCriticalCount > 0 ? 'error' : '#8B4A6B'"
              >
                <v-icon size="22" color="#4A1942">mdi-bell-outline</v-icon>
              </v-badge>
            </v-btn>
          </template>
          <v-card rounded="lg" class="pa-3 border" min-width="320">
            <div class="d-flex justify-space-between align-center mb-2">
              <strong class="text-subtitle-2 text-navy">تنبيهات وإشعارات SEO</strong>
              <v-btn size="x-small" variant="text" color="#8B4A6B" @click="markAllSeoRead">تحديد الكل كمقروء</v-btn>
            </div>
            <v-divider class="mb-2" />
            <div v-if="!recentSeoNotifications.length" class="text-caption text-grey py-3 text-center">
              لا توجد إشعارات SEO غير مقروءة حالياً.
            </div>
            <v-list v-else density="compact" class="py-0">
              <v-list-item
                v-for="item in recentSeoNotifications"
                :key="item.id"
                :subtitle="item.message"
                class="px-1"
                @click="openSeoNotifications"
              >
                <template #title>
                  <div class="d-flex align-center ga-1">
                    <v-chip size="x-small" :color="item.severity === 'critical' ? 'error' : 'warning'" variant="tonal">
                      {{ item.severity }}
                    </v-chip>
                    <span class="text-caption font-weight-bold text-truncate">{{ item.title }}</span>
                  </div>
                </template>
              </v-list-item>
            </v-list>
            <v-divider class="my-2" />
            <v-btn block size="small" variant="tonal" color="#4A1942" to="/dashboard/seo?tab=notifications">
              فتح مركز إشعارات SEO
            </v-btn>
          </v-card>
        </v-menu>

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
        <slot />
      </div>
    </v-main>
  </div>
</template>

<style scoped>
.admin-main {
  min-height: 100vh;
}
.admin-content-container {
  max-width: 1360px;
  margin-inline: auto;
}
.text-navy {
  color: var(--midad-primary, #4A1942);
}
.lh-1 {
  line-height: 1.2;
}
</style>
