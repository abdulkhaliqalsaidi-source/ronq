/**
 * HTTP client using axios.
 * Base URL: /api/v1/ (proxied to Django in dev via vite.config.js)
 * Includes JWT & Token authentication handling, language negotiation, and error normalization.
 */
import axios from 'axios'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api/v1/').replace(/\/?$/, '/')

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
})

// Request interceptor: attach auth tokens & current language
api.interceptors.request.use((config) => {
  const locale = localStorage.getItem('jarir_locale') || 'ar'
  config.headers['Accept-Language'] = locale

  const jwtAccess = localStorage.getItem('jarir_jwt_access')
  const authToken = localStorage.getItem('jarir_auth_token')
  if (jwtAccess) {
    config.headers.Authorization = `Bearer ${jwtAccess}`
  } else if (authToken) {
    config.headers.Authorization = `Token ${authToken}`
  }
  return config
})

// Response interceptor: error normalization & auto-refresh on 401
let isRefreshing = false
let refreshSubscribers = []

function onRefreshed(token) {
  refreshSubscribers.forEach((callback) => callback(token))
  refreshSubscribers = []
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const status = error.response?.status

    // Check if 401 Unauthorized and refresh token exists
    if (status === 401 && !originalRequest._retry) {
      const refreshToken = localStorage.getItem('jarir_jwt_refresh')
      if (refreshToken && !isRefreshing) {
        originalRequest._retry = true
        isRefreshing = true

        try {
          const res = await axios.post(`${API_BASE_URL}auth/token/refresh/`, { refresh: refreshToken })
          const newAccess = res.data.access
          localStorage.setItem('jarir_jwt_access', newAccess)
          if (res.data.refresh) {
            localStorage.setItem('jarir_jwt_refresh', res.data.refresh)
          }
          isRefreshing = false
          onRefreshed(newAccess)
          originalRequest.headers.Authorization = `Bearer ${newAccess}`
          return api(originalRequest)
        } catch (refreshErr) {
          isRefreshing = false
          localStorage.removeItem('jarir_jwt_access')
          localStorage.removeItem('jarir_jwt_refresh')
          localStorage.removeItem('jarir_auth_token')
        }
      }
    }

    const validationMessage = Object.values(error.response?.data || {})
      .flat(Infinity)
      .find((value) => typeof value === 'string')
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      validationMessage ||
      'حدث خطأ في الاتصال. يرجى المحاولة مجدداً.'
    return Promise.reject({ ...error, userMessage: message })
  }
)

// ---------------------------------------------------------------------------
// API methods
// ---------------------------------------------------------------------------

export const storeApi = {
  getSettings: () => api.get('store-settings/'),
  subscribeToNewsletter: (email) => api.post('newsletter/subscribe/', { email }),
  getHeroBanners: () => api.get('cms/hero-banners/'),
  getPromoBanners: () => api.get('cms/promo-banners/'),
  getStaticPage: (slug) => api.get(`pages/${slug}/`),
  getFAQs: () => api.get('faqs/'),
}

export const catalogApi = {
  getCategories: () => api.get('categories/'),
  getCategoryTree: () => api.get('categories/tree/'),
  getBrands: (params = {}) => api.get('brands/', { params }),
  getCollections: () => api.get('collections/'),
  getProducts: (params = {}, config = {}) => api.get('products/', { params, ...config }),
  getProduct: (slug) => api.get(`products/${slug}/`),
  getFacets: (params = {}) => api.get('catalog/facets/', { params }),
}

export const affiliateApi = {
  getProductOffers: (slug) => api.get(`products/${encodeURIComponent(slug)}/offers/`),
  getStores: () => api.get('affiliate/stores/'),
}

export const searchApi = {
  suggest: (query) => api.get('search/suggest/', { params: { q: query } }),
}

export const reviewsApi = {
  getProductReviews: (slug) => api.get(`products/${slug}/reviews/`),
  submitReview: (slug, data) => api.post(`products/${slug}/reviews/`, data),
  voteHelpful: (reviewId) => api.post(`reviews/${reviewId}/helpful/`),
  getProductQuestions: (slug) => api.get(`products/${slug}/questions/`),
  submitQuestion: (slug, data) => api.post(`products/${slug}/questions/`, data),
}

export const blogApi = {
  list: (params = {}) => api.get('blog/', { params }),
  detail: (slug) => api.get(`blog/${encodeURIComponent(slug)}/`),
}

export const seoPublicApi = {
  getMeta: (path) => api.get('seo/meta/', { params: { path } }),
}

export default api
