import adminApi from './admin'

export const seoAdminApi = {
  getOverview: () => adminApi.get('seo/overview/'),
  getSettings: () => adminApi.get('seo/settings/'),
  updateSettings: (payload) => adminApi.patch('seo/settings/', payload),

  runAudit: (payload) => adminApi.post('seo/audit/run/', payload),
  scans: {
    list: (params = {}) => adminApi.get('seo/scans/', { params }),
  },
  auditResults: {
    list: (params = {}) => adminApi.get('seo/audit-results/', { params }),
  },

  alerts: {
    list: (params = {}) => adminApi.get('seo/alerts/', { params }),
    updateStatus: (id, payload) => adminApi.patch(`seo/alerts/${id}/status/`, payload),
    verifyResolve: (id) => adminApi.post(`seo/alerts/${id}/verify-resolve/`),
  },

  notifications: {
    list: (params = {}) => adminApi.get('seo/notifications/', { params }),
    badge: () => adminApi.get('seo/notifications/badge/'),
    markRead: (id) => adminApi.post(`seo/notifications/${id}/read/`),
    markAllRead: () => adminApi.post('seo/notifications/read-all/'),
  },

  recommendations: {
    list: (params = {}) => adminApi.get('seo/recommendations/', { params }),
    generate: () => adminApi.post('seo/recommendations/generate/'),
    preview: (id) => adminApi.get(`seo/recommendations/${id}/preview/`),
    apply: (id, editedChanges = null) =>
      adminApi.post(`seo/recommendations/${id}/apply/`, editedChanges ? { edited_changes: editedChanges } : {}),
    reject: (id, reason = '') => adminApi.post(`seo/recommendations/${id}/reject/`, { reason }),
  },

  products: {
    list: (params = {}) => adminApi.get('seo/products/', { params }),
    update: (id, payload) => adminApi.patch(`seo/products/${id}/`, payload),
  },

  categories: {
    list: (params = {}) => adminApi.get('seo/categories/', { params }),
    update: (id, payload) => adminApi.patch(`seo/categories/${id}/`, payload),
  },

  articles: {
    list: (params = {}) => adminApi.get('seo/articles/', { params }),
    create: (payload) => adminApi.post('seo/articles/', payload),
    update: (id, payload) => adminApi.patch(`seo/articles/${id}/`, payload),
    remove: (id) => adminApi.delete(`seo/articles/${id}/`),
  },

  sitemaps: {
    status: () => adminApi.get('seo/sitemaps/'),
  },

  structuredData: {
    validate: (payload) => adminApi.post('seo/structured-data/validate/', payload),
  },

  searchConsole: {
    analytics: (params = {}) => adminApi.get('seo/search-console/', { params }),
    sync: (days = 28) => adminApi.post('seo/search-console/sync/', { days }),
    inspectUrl: (url) => adminApi.post('seo/search-console/inspect/', { url }),
  },

  cwv: {
    summary: () => adminApi.get('seo/cwv/'),
    measure: (payload) => adminApi.post('seo/cwv/', payload),
  },
}
