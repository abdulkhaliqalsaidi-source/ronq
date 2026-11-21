/**
 * Vue Router — lazy loaded routes for performance (Spec §7)
 * All routes use dynamic import() for code splitting.
 */
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/HomeView.vue'),
    meta: { title: 'مكتبة مداد — ليست مجرد مكتبة' }
  },
  {
    path: '/category/:slug',
    name: 'category',
    component: () => import('@/views/CategoryView.vue'),
    meta: { title: 'تسوق حسب الفئة — مكتبة مداد' }
  },
  {
    path: '/brand/:slug',
    name: 'brand-store',
    component: () => import('@/views/BrandStoreView.vue'),
    meta: { title: 'المتجر الرسمي للعلامة التجارية — مكتبة مداد' }
  },
  {
    path: '/product/:slug',
    name: 'product',
    component: () => import('@/views/ProductView.vue'),
    meta: { title: 'المنتج — مكتبة مداد' }
  },
  {
    path: '/cart',
    name: 'cart',
    component: () => import('@/views/CartView.vue'),
    meta: { title: 'سلة التسوق — مكتبة مداد' }
  },
  {
    path: '/checkout',
    name: 'checkout',
    component: () => import('@/views/CheckoutView.vue'),
    meta: { title: 'إتمام الطلب — مكتبة مداد' }
  },
  {
    path: '/order-success/:number',
    name: 'order-success',
    component: () => import('@/views/OrderSuccessView.vue'),
    meta: { title: 'تم الطلب — مكتبة مداد' }
  },
  {
    path: '/track',
    name: 'track',
    component: () => import('@/views/TrackOrderView.vue'),
    meta: { title: 'تتبع طلبك — مكتبة مداد' }
  },
  {
    path: '/account',
    name: 'account',
    component: () => import('@/views/AccountView.vue'),
    meta: { title: 'حسابي — مكتبة مداد' }
  },
  {
    path: '/wishlist',
    name: 'wishlist',
    component: () => import('@/views/WishlistView.vue'),
    meta: { title: 'قائمة الرغبات — مكتبة مداد' }
  },
  {
    path: '/compare',
    name: 'compare',
    component: () => import('@/views/CompareView.vue'),
    meta: { title: 'مقارنة المنتجات — مكتبة مداد' }
  },
  {
    path: '/trade-in',
    name: 'trade-in',
    component: () => import('@/views/TradeInView.vue'),
    meta: { title: 'خدمة الاستبدال (Trade-In) — مكتبة مداد' }
  },
  {
    path: '/business',
    name: 'business',
    component: () => import('@/views/BusinessView.vue'),
    meta: { title: 'مبيعات الشركات والمدارس (B2B) — مكتبة مداد' }
  },
  {
    path: '/warranty-repair',
    name: 'warranty-repair',
    component: () => import('@/views/WarrantyRepairView.vue'),
    meta: { title: 'مركز الضمان والصيانة (مداد كير) — مكتبة مداد' }
  },
  {
    path: '/customer-care',
    name: 'customer-care',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'خدمة العملاء — مكتبة مداد', infoPage: 'customerCare' }
  },
  {
    path: '/returns',
    name: 'returns',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الإرجاع والاستبدال — مكتبة مداد', infoPage: 'returns' }
  },
  {
    path: '/warranty',
    name: 'warranty',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الضمان والصيانة — مكتبة مداد', infoPage: 'warranty' }
  },
  {
    path: '/catalogue',
    name: 'catalogue',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الكتالوجات والعروض — مكتبة مداد', infoPage: 'catalogue' }
  },
  {
    path: '/installments',
    name: 'installments',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'خيارات التقسيط — مكتبة مداد', infoPage: 'installments' }
  },
  {
    path: '/about',
    name: 'about',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'عن مكتبة مداد', infoPage: 'about' }
  },
  {
    path: '/dashboard/login',
    name: 'admin-login',
    component: () => import('@/views/admin/AdminLoginView.vue'),
    meta: { title: 'تسجيل دخول الإدارة — مِداد', layout: 'admin', guestOnlyAdmin: true }
  },
  {
    path: '/dashboard',
    component: () => import('@/components/admin/AdminLayout.vue'),
    meta: { layout: 'admin', requiresAdmin: true },
    children: [
      {
        path: '',
        name: 'admin-overview',
        component: () => import('@/views/admin/AdminOverviewView.vue'),
        meta: { title: 'لوحة التحكم — مِداد', adminTitle: 'النظرة العامة', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'catalog',
        name: 'admin-catalog',
        component: () => import('@/views/admin/AdminCatalogView.vue'),
        meta: { title: 'المنتجات والأقسام — مِداد', adminTitle: 'المنتجات والأقسام والماركات', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'orders',
        name: 'admin-orders',
        component: () => import('@/views/admin/AdminOrdersView.vue'),
        meta: { title: 'الطلبات والمدفوعات — مِداد', adminTitle: 'الطلبات والشحن والمدفوعات', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'marketing',
        name: 'admin-marketing',
        component: () => import('@/views/admin/AdminMarketingView.vue'),
        meta: { title: 'العملاء والتسويق — مِداد', adminTitle: 'العملاء والتسويق والتقييمات', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'services',
        name: 'admin-services',
        component: () => import('@/views/admin/AdminServicesView.vue'),
        meta: { title: 'الخدمات المتخصصة — مِداد', adminTitle: 'الخدمات المتخصصة (B2B / الاستبدال / الصيانة)', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'notifications',
        name: 'admin-notifications',
        component: () => import('@/views/admin/AdminNotificationsView.vue'),
        meta: { title: 'الإشعارات والقوالب — مِداد', adminTitle: 'الإشعارات وسجل الإرسال', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: () => import('@/views/admin/AdminSettingsView.vue'),
        meta: { title: 'إعدادات المتجر — مِداد', adminTitle: 'إعدادات المتجر والهوية', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'cms',
        name: 'admin-cms',
        component: () => import('@/views/admin/AdminCmsView.vue'),
        meta: { title: 'المحتوى والبانرات — مِداد', adminTitle: 'إدارة المحتوى والبانرات (CMS)', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'audit-logs',
        name: 'admin-audit-logs',
        component: () => import('@/views/admin/AdminAuditLogsView.vue'),
        meta: { title: 'سجل التدقيق — مِداد', adminTitle: 'سجل التدقيق والعمليات', layout: 'admin', requiresAdmin: true }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'الصفحة غير موجودة — مكتبة مداد' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    return { top: 0, behavior: 'smooth' }
  }
})

router.beforeEach(async (to) => {
  if (!to.meta.requiresAdmin && !to.meta.guestOnlyAdmin) {
    return true
  }

  const { useAdminAuthStore } = await import('@/stores/adminAuth')
  const adminAuth = useAdminAuthStore()

  if (!adminAuth.initialized) {
    await adminAuth.fetchMe()
  }

  if (to.meta.requiresAdmin && !adminAuth.isAuthenticated) {
    return { name: 'admin-login', query: { redirect: to.fullPath } }
  }

  if (to.meta.requiredPerm && !adminAuth.hasPermission(to.meta.requiredPerm)) {
    return { name: 'admin-overview' }
  }

  if (to.meta.guestOnlyAdmin && adminAuth.isAuthenticated) {
    return { name: 'admin-overview' }
  }

  return true
})

// Update page title on navigation
router.afterEach((to) => {
  document.title = to.meta.title || 'مكتبة مداد'
})

export default router
