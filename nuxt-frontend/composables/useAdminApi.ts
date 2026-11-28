import type { ApiResponse } from './useApi'

export const ADMIN_ACCESS_KEY = 'midad_admin_jwt_access'
export const ADMIN_REFRESH_KEY = 'midad_admin_jwt_refresh'

function resolveClientApiBase(): string {
  try {
    const config = useRuntimeConfig()
    return (config.public.apiBase || '/api/v1').replace(/\/?$/, '/')
  } catch {
    return '/api/v1/'
  }
}

let refreshingPromise: Promise<string | null> | null = null

async function refreshAdminAccessToken(): Promise<string | null> {
  if (!import.meta.client) return null
  if (refreshingPromise) return refreshingPromise

  const refresh = window.localStorage.getItem(ADMIN_REFRESH_KEY)
  if (!refresh) return null

  refreshingPromise = (async () => {
    try {
      const baseURL = resolveClientApiBase()
      const res = await $fetch<{ access: string; refresh?: string }>(`${baseURL}auth/token/refresh/`, {
        method: 'POST',
        body: { refresh },
      })
      window.localStorage.setItem(ADMIN_ACCESS_KEY, res.access)
      if (res.refresh) {
        window.localStorage.setItem(ADMIN_REFRESH_KEY, res.refresh)
      }
      return res.access
    } catch {
      window.localStorage.removeItem(ADMIN_ACCESS_KEY)
      window.localStorage.removeItem(ADMIN_REFRESH_KEY)
      return null
    } finally {
      refreshingPromise = null
    }
  })()

  return refreshingPromise
}

function buildAdminError(err: unknown) {
  const raw = err as {
    statusCode?: number
    status?: number
    data?: Record<string, unknown>
    response?: { status?: number; _data?: Record<string, unknown> }
  }
  const payload = raw?.data || raw?.response?._data || {}
  const detail =
    (typeof payload?.detail === 'string' && payload.detail) ||
    (typeof payload?.message === 'string' && payload.message)
  const firstFieldError = Object.values(payload)
    .flat(Infinity)
    .find((v): v is string => typeof v === 'string')

  const error = new Error(detail || firstFieldError || 'حدث خطأ أثناء الاتصال بالخادم.') as Error & {
    response?: { status?: number; data?: Record<string, unknown> }
    userMessage: string
  }
  error.response = { status: raw?.statusCode || raw?.status, data: payload }
  error.userMessage = detail || firstFieldError || 'حدث خطأ أثناء الاتصال بالخادم.'
  return error
}

async function adminRequest<T>(
  method: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE',
  path: string,
  options: {
    params?: Record<string, unknown>
    body?: Record<string, unknown> | FormData
    responseType?: 'json' | 'blob'
  } = {},
  retried = false
): Promise<ApiResponse<T>> {
  const baseURL = `${resolveClientApiBase()}admin/`
  const cleanPath = path.replace(/^\//, '')

  const headers: Record<string, string> = {
    'Accept-Language': import.meta.client ? (window.localStorage.getItem('jarir_locale') || 'ar') : 'ar',
  }
  if (import.meta.client) {
    const token = window.localStorage.getItem(ADMIN_ACCESS_KEY)
    if (token) headers.Authorization = `Bearer ${token}`
  }

  const query: Record<string, unknown> = {}
  if (options.params) {
    for (const [k, v] of Object.entries(options.params)) {
      if (v !== undefined && v !== null && v !== '') query[k] = v
    }
  }

  try {
    const data = await $fetch<T>(`${baseURL}${cleanPath}`, {
      method,
      headers,
      query: Object.keys(query).length ? query : undefined,
      body: options.body,
      responseType: options.responseType === 'blob' ? 'blob' : undefined,
    })
    return { data }
  } catch (err) {
    const raw = err as { statusCode?: number; status?: number; response?: { status?: number } }
    const status = raw?.statusCode || raw?.status || raw?.response?.status
    if (status === 401 && !retried) {
      const nextToken = await refreshAdminAccessToken()
      if (nextToken) {
        return adminRequest<T>(method, path, options, true)
      }
    }
    throw buildAdminError(err)
  }
}

export const adminApi = {
  get: <T = Record<string, unknown>>(path: string, config: { params?: Record<string, unknown>; responseType?: 'json' | 'blob' } = {}) =>
    adminRequest<T>('GET', path, { params: config.params, responseType: config.responseType }),
  post: <T = Record<string, unknown>>(path: string, body?: Record<string, unknown> | FormData) =>
    adminRequest<T>('POST', path, { body }),
  patch: <T = Record<string, unknown>>(path: string, body?: Record<string, unknown> | FormData) =>
    adminRequest<T>('PATCH', path, { body }),
  put: <T = Record<string, unknown>>(path: string, body?: Record<string, unknown> | FormData) =>
    adminRequest<T>('PUT', path, { body }),
  delete: <T = Record<string, unknown>>(path: string) =>
    adminRequest<T>('DELETE', path),
}

export function makeAdminCrudApi<T = Record<string, unknown>>(resource: string) {
  return {
    list: (params: Record<string, unknown> = {}) => adminApi.get<T[]>(`${resource}/`, { params }),
    create: (payload: Record<string, unknown> | FormData) => adminApi.post<T>(`${resource}/`, payload),
    update: (id: number | string, payload: Record<string, unknown> | FormData) =>
      adminApi.patch<T>(`${resource}/${id}/`, payload),
    remove: (id: number | string) => adminApi.delete(`${resource}/${id}/`),
  }
}

export const adminAuthApi = {
  login: (username: string, password: string) => adminApi.post('auth/login/', { username, password }),
  me: () => adminApi.get('auth/me/'),
}

export const adminDashboardApi = {
  getOverview: () => adminApi.get('overview/'),
  getAuditLogs: (params: Record<string, unknown> = {}) => adminApi.get('audit-logs/', { params }),
}

export const adminSettingsApi = {
  get: () => adminApi.get('settings/'),
  update: (payload: Record<string, unknown> | FormData) => adminApi.patch('settings/', payload),
}

export const adminAffiliateApi = {
  stores: makeAdminCrudApi('affiliate/stores'),
  offers: makeAdminCrudApi('affiliate/offers'),
  clicks: makeAdminCrudApi('affiliate/clicks'),
  feeds: makeAdminCrudApi('affiliate/feeds'),
  syncRuns: makeAdminCrudApi('affiliate/sync-runs'),
  analytics: (params: Record<string, unknown> = {}) => adminApi.get('affiliate/analytics/', { params }),
  syncFeed: (id: number | string, dryRun = true, immediate = true) =>
    adminApi.post(`affiliate/feeds/${id}/sync/`, { dry_run: dryRun, immediate }),
  quickCreateProduct: (payload: Record<string, unknown>) => adminApi.post('affiliate/quick-product/', payload),
  downloadFeedTemplate: (format = 'csv') =>
    adminApi.get<Blob>('affiliate/feed-template/', { params: { template: format }, responseType: 'blob' }),
}

export const adminCmsApi = {
  heroBanners: makeAdminCrudApi('hero-banners'),
  promoBanners: makeAdminCrudApi('promo-banners'),
  pages: makeAdminCrudApi('pages'),
  faqs: makeAdminCrudApi('faqs'),
}

export const adminCatalogApi = {
  categories: makeAdminCrudApi('categories'),
  brands: makeAdminCrudApi('brands'),
  products: makeAdminCrudApi('products'),
  productImages: makeAdminCrudApi('product-images'),
  productVariants: makeAdminCrudApi('product-variants'),
}

export const adminMarketingApi = {
  reviews: makeAdminCrudApi('reviews'),
  subscribers: makeAdminCrudApi('subscribers'),
}

export const adminNotificationsApi = {
  templates: makeAdminCrudApi('notification-templates'),
  logs: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('notification-logs/', { params }),
  },
}

export const seoAdminApi = {
  getOverview: () => adminApi.get('seo/overview/'),
  getSettings: () => adminApi.get('seo/settings/'),
  updateSettings: (payload: Record<string, unknown>) => adminApi.patch('seo/settings/', payload),
  runAudit: (payload: Record<string, unknown>) => adminApi.post('seo/audit/run/', payload),
  scans: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/scans/', { params }),
  },
  auditResults: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/audit-results/', { params }),
  },
  alerts: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/alerts/', { params }),
    updateStatus: (id: number | string, payload: Record<string, unknown>) =>
      adminApi.patch(`seo/alerts/${id}/status/`, payload),
    verifyResolve: (id: number | string) => adminApi.post(`seo/alerts/${id}/verify-resolve/`),
  },
  notifications: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/notifications/', { params }),
    badge: () => adminApi.get('seo/notifications/badge/'),
    markRead: (id: number | string) => adminApi.post(`seo/notifications/${id}/read/`),
    markAllRead: () => adminApi.post('seo/notifications/read-all/'),
  },
  recommendations: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/recommendations/', { params }),
    generate: () => adminApi.post('seo/recommendations/generate/'),
    preview: (id: number | string) => adminApi.get(`seo/recommendations/${id}/preview/`),
    apply: (id: number | string, editedChanges: Record<string, unknown> | null = null) =>
      adminApi.post(`seo/recommendations/${id}/apply/`, editedChanges ? { edited_changes: editedChanges } : {}),
    reject: (id: number | string, reason = '') =>
      adminApi.post(`seo/recommendations/${id}/reject/`, { reason }),
  },
  products: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/products/', { params }),
    update: (id: number | string, payload: Record<string, unknown>) =>
      adminApi.patch(`seo/products/${id}/`, payload),
  },
  categories: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/categories/', { params }),
    update: (id: number | string, payload: Record<string, unknown>) =>
      adminApi.patch(`seo/categories/${id}/`, payload),
  },
  articles: {
    list: (params: Record<string, unknown> = {}) => adminApi.get('seo/articles/', { params }),
    create: (payload: Record<string, unknown>) => adminApi.post('seo/articles/', payload),
    update: (id: number | string, payload: Record<string, unknown>) =>
      adminApi.patch(`seo/articles/${id}/`, payload),
    remove: (id: number | string) => adminApi.delete(`seo/articles/${id}/`),
  },
  sitemaps: {
    status: () => adminApi.get('seo/sitemaps/'),
  },
  structuredData: {
    validate: (payload: Record<string, unknown>) => adminApi.post('seo/structured-data/validate/', payload),
  },
  searchConsole: {
    analytics: (params: Record<string, unknown> = {}) => adminApi.get('seo/search-console/', { params }),
    sync: (days = 28) => adminApi.post('seo/search-console/sync/', { days }),
    inspectUrl: (url: string) => adminApi.post('seo/search-console/inspect/', { url }),
  },
  cwv: {
    summary: () => adminApi.get('seo/cwv/'),
    measure: (payload: Record<string, unknown>) => adminApi.post('seo/cwv/', payload),
  },
}
