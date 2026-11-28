/**
 * Vue Router — lazy loaded routes for performance
 * All routes use dynamic import() for code splitting.
 */
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/HomeView.vue'),
    meta: { title: 'رَوْنَق — رونقكِ بأفضل سعر | جمال وعطور وأزياء' }
  },
  {
    path: '/category/:slug',
    name: 'category',
    component: () => import('@/views/CategoryView.vue'),
    meta: { title: 'تسوق حسب القسم — رَوْنَق للجمال' }
  },
  {
    path: '/brand/:slug',
    name: 'brand-store',
    component: () => import('@/views/BrandStoreView.vue'),
    meta: { title: 'العلامة التجارية — رَوْنَق للجمال' }
  },
  {
    path: '/product/:slug',
    name: 'product',
    component: () => import('@/views/ProductView.vue'),
    meta: { title: 'تفاصيل المنتج — رَوْنَق للجمال' }
  },
  {
    path: '/wishlist',
    name: 'wishlist',
    component: () => import('@/views/WishlistView.vue'),
    meta: { title: 'قائمة الرغبات — رَوْنَق للجمال' }
  },
  {
    path: '/compare',
    name: 'compare',
    component: () => import('@/views/CompareView.vue'),
    meta: { title: 'مقارنة المنتجات — رَوْنَق للجمال' }
  },
  {
    path: '/customer-care',
    name: 'customer-care',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'خدمة العملاء — رَوْنَق للجمال', infoPage: 'customerCare' }
  },
  {
    path: '/about',
    name: 'about',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'عن منصة رَوْنَق للجمال', infoPage: 'about' }
  },
  {
    path: '/affiliate-disclosure',
    name: 'affiliate-disclosure',
    component: () => import('@/views/AffiliateDisclosureView.vue'),
    meta: { title: 'الإفصاح عن روابط العمولة — رَوْنَق' }
  },
  {
    path: '/blog',
    name: 'blog-list',
    component: () => import('@/views/BlogListView.vue'),
    meta: { title: 'المقالات وأدلة الشراء — رَوْنَق للجمال' }
  },
  {
    path: '/blog/:slug',
    name: 'blog-article',
    component: () => import('@/views/BlogArticleView.vue'),
    meta: { title: 'مقال — رَوْنَق للجمال' }
  },
  {
    path: '/pages/:slug',
    name: 'static-page',
    component: () => import('@/views/StaticPageView.vue'),
    meta: { title: 'صفحة — رَوْنَق للجمال' }
  },
  {
    path: '/landing/:slug',
    name: 'landing-page',
    component: () => import('@/views/StaticPageView.vue'),
    meta: { title: 'عروض خاصة — رَوْنَق للجمال' }
  },
  {
    path: '/dashboard/login',
    name: 'admin-login',
    component: () => import('@/views/admin/AdminLoginView.vue'),
    meta: { title: 'تسجيل دخول الإدارة — رَوْنَق', layout: 'admin', guestOnlyAdmin: true }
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
        meta: { title: 'لوحة التحكم — رَوْنَق', adminTitle: 'النظرة العامة', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'catalog',
        name: 'admin-catalog',
        component: () => import('@/views/admin/AdminCatalogView.vue'),
        meta: { title: 'المنتجات والأقسام — رَوْنَق', adminTitle: 'المنتجات والأقسام والماركات', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'marketing',
        name: 'admin-marketing',
        component: () => import('@/views/admin/AdminMarketingView.vue'),
        meta: { title: 'التقييمات والنشرة — رَوْنَق', adminTitle: 'التقييمات والمشتركين', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'notifications',
        name: 'admin-notifications',
        component: () => import('@/views/admin/AdminNotificationsView.vue'),
        meta: { title: 'الإشعارات والقوالب — رَوْنَق', adminTitle: 'الإشعارات وسجل الإرسال', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'settings',
        name: 'admin-settings',
        component: () => import('@/views/admin/AdminSettingsView.vue'),
        meta: { title: 'إعدادات المتجر — رَوْنَق', adminTitle: 'إعدادات المتجر والهوية', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'affiliate',
        name: 'admin-affiliate',
        component: () => import('@/views/admin/AdminAffiliateView.vue'),
        meta: { title: 'التسويق بالعمولة — رَوْنَق', adminTitle: 'التسويق بالعمولة', layout: 'admin', requiresAdmin: true, requiredPerm: 'affiliate.view_affiliatestore' }
      },
      {
        path: 'cms',
        name: 'admin-cms',
        component: () => import('@/views/admin/AdminCmsView.vue'),
        meta: { title: 'المحتوى والبانرات — رَوْنَق', adminTitle: 'إدارة المحتوى والبانرات (CMS)', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'audit-logs',
        name: 'admin-audit-logs',
        component: () => import('@/views/admin/AdminAuditLogsView.vue'),
        meta: { title: 'سجل التدقيق — رَوْنَق', adminTitle: 'سجل التدقيق والعمليات', layout: 'admin', requiresAdmin: true }
      },
      {
        path: 'seo',
        name: 'admin-seo',
        component: () => import('@/views/admin/AdminSeoView.vue'),
        meta: { title: 'نظام إدارة وتحليل SEO — رَوْنَق', adminTitle: 'نظام إدارة وتحليل SEO', layout: 'admin', requiresAdmin: true }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'الصفحة غير موجودة — رَوْنَق للجمال' }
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
  document.title = to.meta.title || 'رَوْنَق — رونقكِ بأفضل سعر'
})

export default router
