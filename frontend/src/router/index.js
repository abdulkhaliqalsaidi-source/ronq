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
    meta: { title: 'مكتبة جرير — ليست مجرد مكتبة' }
  },
  {
    path: '/category/:slug',
    name: 'category',
    component: () => import('@/views/CategoryView.vue'),
    meta: { title: 'تسوق حسب الفئة — مكتبة جرير' }
  },
  {
    path: '/brand/:slug',
    name: 'brand-store',
    component: () => import('@/views/BrandStoreView.vue'),
    meta: { title: 'المتجر الرسمي للعلامة التجارية — مكتبة جرير' }
  },
  {
    path: '/product/:slug',
    name: 'product',
    component: () => import('@/views/ProductView.vue'),
    meta: { title: 'المنتج — مكتبة جرير' }
  },
  {
    path: '/cart',
    name: 'cart',
    component: () => import('@/views/CartView.vue'),
    meta: { title: 'سلة التسوق — مكتبة جرير' }
  },
  {
    path: '/checkout',
    name: 'checkout',
    component: () => import('@/views/CheckoutView.vue'),
    meta: { title: 'إتمام الطلب — مكتبة جرير' }
  },
  {
    path: '/order-success/:number',
    name: 'order-success',
    component: () => import('@/views/OrderSuccessView.vue'),
    meta: { title: 'تم الطلب — مكتبة جرير' }
  },
  {
    path: '/track',
    name: 'track',
    component: () => import('@/views/TrackOrderView.vue'),
    meta: { title: 'تتبع طلبك — مكتبة جرير' }
  },
  {
    path: '/account',
    name: 'account',
    component: () => import('@/views/AccountView.vue'),
    meta: { title: 'حسابي — مكتبة جرير' }
  },
  {
    path: '/wishlist',
    name: 'wishlist',
    component: () => import('@/views/WishlistView.vue'),
    meta: { title: 'قائمة الرغبات — مكتبة جرير' }
  },
  {
    path: '/compare',
    name: 'compare',
    component: () => import('@/views/CompareView.vue'),
    meta: { title: 'مقارنة المنتجات — مكتبة جرير' }
  },
  {
    path: '/trade-in',
    name: 'trade-in',
    component: () => import('@/views/TradeInView.vue'),
    meta: { title: 'خدمة الاستبدال (Trade-In) — مكتبة جرير' }
  },
  {
    path: '/business',
    name: 'business',
    component: () => import('@/views/BusinessView.vue'),
    meta: { title: 'مبيعات الشركات والمدارس (B2B) — مكتبة جرير' }
  },
  {
    path: '/warranty-repair',
    name: 'warranty-repair',
    component: () => import('@/views/WarrantyRepairView.vue'),
    meta: { title: 'مركز الضمان والصيانة (جرير كير) — مكتبة جرير' }
  },
  {
    path: '/branches',
    name: 'branches',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'فروع جرير — مكتبة جرير', infoPage: 'branches' }
  },
  {
    path: '/customer-care',
    name: 'customer-care',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'خدمة العملاء — مكتبة جرير', infoPage: 'customerCare' }
  },
  {
    path: '/returns',
    name: 'returns',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الإرجاع والاستبدال — مكتبة جرير', infoPage: 'returns' }
  },
  {
    path: '/warranty',
    name: 'warranty',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الضمان والصيانة — مكتبة جرير', infoPage: 'warranty' }
  },
  {
    path: '/catalogue',
    name: 'catalogue',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'الكتالوجات والعروض — مكتبة جرير', infoPage: 'catalogue' }
  },
  {
    path: '/installments',
    name: 'installments',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'خيارات التقسيط — مكتبة جرير', infoPage: 'installments' }
  },
  {
    path: '/about',
    name: 'about',
    component: () => import('@/views/StoreInfoView.vue'),
    meta: { title: 'عن مكتبة جرير', infoPage: 'about' }
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'الصفحة غير موجودة — مكتبة جرير' }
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

// Update page title on navigation
router.afterEach((to) => {
  document.title = to.meta.title || 'مكتبة جرير'
})

export default router
