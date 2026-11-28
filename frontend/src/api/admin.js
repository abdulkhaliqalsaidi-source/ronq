import axios from 'axios'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1/').replace(/\/?$/, '/')
const ADMIN_ACCESS_KEY = 'midad_admin_jwt_access'
const ADMIN_REFRESH_KEY = 'midad_admin_jwt_refresh'

const adminApi = axios.create({
  baseURL: `${API_BASE_URL}admin/`,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
})

adminApi.interceptors.request.use((config) => {
  const token = localStorage.getItem(ADMIN_ACCESS_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  config.headers['Accept-Language'] = localStorage.getItem('jarir_locale') || 'ar'
  return config
})

let isRefreshing = false
let refreshQueue = []

function resolveQueue(token) {
  refreshQueue.forEach((cb) => cb(token))
  refreshQueue = []
}

adminApi.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (error.response?.status === 401 && !originalRequest._retry) {
      const refresh = localStorage.getItem(ADMIN_REFRESH_KEY)
      if (refresh) {
        if (isRefreshing) {
          return new Promise((resolve) => {
            refreshQueue.push((newToken) => {
              originalRequest.headers.Authorization = `Bearer ${newToken}`
              resolve(adminApi(originalRequest))
            })
          })
        }
        originalRequest._retry = true
        isRefreshing = true
        try {
          const res = await axios.post(`${API_BASE_URL}auth/token/refresh/`, { refresh })
          const newAccess = res.data.access
          localStorage.setItem(ADMIN_ACCESS_KEY, newAccess)
          if (res.data.refresh) {
            localStorage.setItem(ADMIN_REFRESH_KEY, res.data.refresh)
          }
          isRefreshing = false
          resolveQueue(newAccess)
          originalRequest.headers.Authorization = `Bearer ${newAccess}`
          return adminApi(originalRequest)
        } catch {
          isRefreshing = false
          refreshQueue = []
          localStorage.removeItem(ADMIN_ACCESS_KEY)
          localStorage.removeItem(ADMIN_REFRESH_KEY)
        }
      }
    }

    const detail = error.response?.data?.detail || error.response?.data?.message
    const firstFieldError = Object.values(error.response?.data || {})
      .flat(Infinity)
      .find((v) => typeof v === 'string')
    return Promise.reject({
      ...error,
      userMessage: detail || firstFieldError || 'حدث خطأ أثناء الاتصال بالخادم.',
    })
  }
)

export const adminAuthApi = {
  login: (username, password) => adminApi.post('auth/login/', { username, password }),
  me: () => adminApi.get('auth/me/'),
}

export const adminDashboardApi = {
  getOverview: () => adminApi.get('overview/'),
  getAuditLogs: (params = {}) => adminApi.get('audit-logs/', { params }),
}

export const adminSettingsApi = {
  get: () => adminApi.get('settings/'),
  update: (payload) => {
    const isFormData = payload instanceof FormData
    return adminApi.patch('settings/', payload, isFormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {})
  },
}

export const adminAffiliateApi = {
  stores: makeCrudApi('affiliate/stores'),
  offers: makeCrudApi('affiliate/offers'),
  clicks: makeCrudApi('affiliate/clicks'),
  feeds: makeCrudApi('affiliate/feeds'),
  syncRuns: makeCrudApi('affiliate/sync-runs'),
  analytics: (params = {}) => adminApi.get('affiliate/analytics/', { params }),
  syncFeed: (id, dryRun = true, immediate = true) =>
    adminApi.post(`affiliate/feeds/${id}/sync/`, { dry_run: dryRun, immediate }),
  quickCreateProduct: (payload) => adminApi.post('affiliate/quick-product/', payload),
  downloadFeedTemplate: (format = 'csv') =>
    adminApi.get('affiliate/feed-template/', { params: { template: format }, responseType: 'blob' }),
}

function makeCrudApi(resource) {
  return {
    list: (params = {}) => adminApi.get(`${resource}/`, { params }),
    create: (payload) => {
      const isFormData = payload instanceof FormData
      return adminApi.post(`${resource}/`, payload, isFormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {})
    },
    update: (id, payload) => {
      const isFormData = payload instanceof FormData
      return adminApi.patch(`${resource}/${id}/`, payload, isFormData ? { headers: { 'Content-Type': 'multipart/form-data' } } : {})
    },
    remove: (id) => adminApi.delete(`${resource}/${id}/`),
  }
}

export const adminCmsApi = {
  heroBanners: makeCrudApi('hero-banners'),
  promoBanners: makeCrudApi('promo-banners'),
  pages: makeCrudApi('pages'),
  faqs: makeCrudApi('faqs'),
}

export const adminCatalogApi = {
  categories: makeCrudApi('categories'),
  brands: makeCrudApi('brands'),
  products: makeCrudApi('products'),
  productImages: makeCrudApi('product-images'),
  productVariants: makeCrudApi('product-variants'),
}

export const adminMarketingApi = {
  reviews: makeCrudApi('reviews'),
  subscribers: makeCrudApi('subscribers'),
}

export const adminNotificationsApi = {
  templates: makeCrudApi('notification-templates'),
  logs: {
    list: (params = {}) => adminApi.get('notification-logs/', { params }),
  },
}

export { ADMIN_ACCESS_KEY, ADMIN_REFRESH_KEY }
export default adminApi
