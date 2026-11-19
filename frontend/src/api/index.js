/**
 * HTTP client using axios.
 * Base URL: /api/v1/ (proxied to Django in dev via vite.config.js)
 * Includes JWT & Token authentication handling, language negotiation, and error normalization.
 */
import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/',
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
          const res = await axios.post('/api/v1/auth/token/refresh/', { refresh: refreshToken })
          const newAccess = res.data.access
          localStorage.setItem('jarir_jwt_access', newAccess)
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
  getBranches: () => api.get('branches/'),
  subscribeToNewsletter: (email) => api.post('newsletter/subscribe/', { email }),
  getHeroBanners: () => api.get('cms/hero-banners/'),
  getPromoBanners: () => api.get('cms/promo-banners/'),
  getStaticPage: (slug) => api.get(`cms/pages/${slug}/`),
  getFAQs: () => api.get('cms/faqs/'),
}

export const catalogApi = {
  getCategories: () => api.get('categories/'),
  getCategoryTree: () => api.get('categories/tree/'),
  getBrands: (params = {}) => api.get('brands/', { params }),
  getCollections: () => api.get('collections/'),
  getProducts: (params = {}, config = {}) => api.get('products/', { params, ...config }),
  getProduct: (slug) => api.get(`products/${slug}/`),
  getBundles: () => api.get('bundles/'),
  getFacets: (params = {}) => api.get('catalog/facets/', { params }),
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

export const promotionsApi = {
  previewCoupon: (code, subtotal) => api.post('promotions/coupons/preview/', { code, subtotal }),
  checkBankBin: (card_bin, subtotal) => api.post('promotions/bank-offers/check/', { card_bin, subtotal }),
}

export const deliveryApi = {
  getZones: () => api.get('delivery-zones/'),
}

export const paymentsApi = {
  getMethods: () => api.get('payment-methods/'),
}

export const digitalApi = {
  revealCode: (payload) => api.post('digital-vault/reveal/', payload),
}

export const tradeInApi = {
  getModels: (params = {}) => api.get('trade-in/models/', { params }),
  estimate: (payload) => api.post('trade-in/estimate/', payload),
}

export const b2bApi = {
  submitRFQ: (payload) => api.post('b2b/rfq/', payload),
  getRFQ: (rfqNumber) => api.get(`b2b/rfq/${rfqNumber}/`),
}

export const repairsApi = {
  createTicket: (payload) => api.post('repairs/tickets/', payload),
  trackTicket: (params = {}) => api.get('repairs/track/', { params }),
}

export const returnsApi = {
  submitReturn: (payload) => api.post('returns/request/', payload),
  getReturn: (number) => api.get(`returns/${number}/`),
}

export const loyaltyApi = {
  getCard: () => api.get('loyalty/card/'),
  issueCard: (payload = {}) => api.post('loyalty/card/issue/', payload),
}

export const privacyApi = {
  exportData: () => api.get('customer/data-export/'),
  requestErasure: () => api.post('customer/data-erasure/'),
}

export const ordersApi = {
  createOrder: (payload) => api.post('orders/', payload),
  trackOrder: (payload) => api.post('orders/track/', payload),
  getInvoice: (orderNumber) => api.get(`orders/${orderNumber}/invoice/`),
  uploadPaymentProof: (orderNumber, formData) =>
    api.post(`orders/${orderNumber}/payment-proof/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
}

export const accountApi = {
  requestPhoneCode: (phone, countryCode = 'SA') =>
    api.post('auth/phone/request-code/', { phone, country_code: countryCode }),
  verifyPhoneCode: (phone, code) =>
    api.post('auth/phone/verify-code/', { phone, code }),
  getProfile: () => api.get('auth/me/'),
  updateProfile: (data) => api.patch('auth/me/', data),
  getOrders: () => api.get('auth/orders/'),
  logout: () => api.post('auth/logout/'),
}

export default api
