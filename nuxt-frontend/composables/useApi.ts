import type {
  AffiliateOffer,
  AffiliateStoreInfo,
  BlogArticle,
  Brand,
  Category,
  HeroBanner,
  Product,
  PromoBanner,
  StaticPageData,
  StoreSettings,
} from '~/types/catalog'
import type { PublicSeoMetaPayload } from '~/types/seo'
import type { PaginatedResponse } from '~/types/admin'
import { resolveEnvBackendOrigin } from '~/utils/backendOrigin'

export interface ApiResponse<T> {
  data: T
}

export interface ApiError extends Error {
  statusCode?: number
  response?: { status?: number; data?: Record<string, unknown> }
  userMessage: string
  code?: string
}

export function resolvePublicApiBase(): string {
  try {
    const config = useRuntimeConfig()
    if (import.meta.server) {
      return `${resolveEnvBackendOrigin(config.apiBaseInternal)}/api/v1/`
    }
    return (config.public.apiBase || '/api/v1').replace(/\/?$/, '/')
  } catch {
    return '/api/v1/'
  }
}

function resolveLanguageHeader(): string {
  if (import.meta.client) {
    try {
      return window.localStorage.getItem('jarir_locale') || 'ar'
    } catch {
      return 'ar'
    }
  }
  try {
    const cookie = useCookie<string>('jarir_locale')
    return cookie.value || 'ar'
  } catch {
    return 'ar'
  }
}

function normalizeFetchError(err: unknown): ApiError {
  const raw = err as {
    name?: string
    message?: string
    statusCode?: number
    status?: number
    data?: Record<string, unknown>
    response?: { status?: number; _data?: Record<string, unknown> }
  }
  const status = raw?.statusCode || raw?.status || raw?.response?.status
  const payload = raw?.data || raw?.response?._data || {}
  const validationMessage = Object.values(payload)
    .flat(Infinity)
    .find((v): v is string => typeof v === 'string')

  const userMessage =
    (typeof payload?.detail === 'string' && payload.detail) ||
    (typeof payload?.message === 'string' && payload.message) ||
    validationMessage ||
    'حدث خطأ في الاتصال. يرجى المحاولة مجدداً.'

  const apiError = new Error(userMessage) as ApiError
  apiError.statusCode = status
  apiError.response = { status, data: payload }
  apiError.userMessage = userMessage
  if (raw?.name === 'AbortError') {
    apiError.code = 'ERR_CANCELED'
  }
  return apiError
}

async function publicRequest<T>(
  path: string,
  options: {
    method?: 'GET' | 'POST'
    params?: Record<string, unknown>
    body?: Record<string, unknown>
    signal?: AbortSignal
  } = {}
): Promise<ApiResponse<T>> {
  const baseURL = resolvePublicApiBase()
  const cleanPath = path.replace(/^\//, '')

  const query: Record<string, unknown> = {}
  if (options.params) {
    for (const [k, v] of Object.entries(options.params)) {
      if (v !== undefined && v !== null && v !== '') {
        query[k] = v
      }
    }
  }

  try {
    const data = await $fetch<T>(`${baseURL}${cleanPath}`, {
      method: options.method || 'GET',
      query: Object.keys(query).length ? query : undefined,
      body: options.body,
      signal: options.signal,
      headers: {
        'Accept-Language': resolveLanguageHeader(),
      },
    })
    return { data }
  } catch (err) {
    throw normalizeFetchError(err)
  }
}

export const storeApi = {
  getSettings: () => publicRequest<StoreSettings>('store-settings/'),
  subscribeToNewsletter: (email: string) =>
    publicRequest<{ detail?: string }>('newsletter/subscribe/', { method: 'POST', body: { email } }),
  getHeroBanners: () => publicRequest<HeroBanner[] | PaginatedResponse<HeroBanner>>('cms/hero-banners/'),
  getPromoBanners: () => publicRequest<PromoBanner[] | PaginatedResponse<PromoBanner>>('cms/promo-banners/'),
  getStaticPage: (slug: string) => publicRequest<StaticPageData>(`pages/${encodeURIComponent(slug)}/`),
  getFAQs: () => publicRequest<Array<Record<string, unknown>>>('faqs/'),
}

export const catalogApi = {
  getCategories: () => publicRequest<Category[] | PaginatedResponse<Category>>('categories/'),
  getCategoryTree: () => publicRequest<Category[]>('categories/tree/'),
  getBrands: (params: Record<string, unknown> = {}) =>
    publicRequest<Brand[] | PaginatedResponse<Brand>>('brands/', { params }),
  getCollections: () => publicRequest<Array<Record<string, unknown>>>('collections/'),
  getProducts: (params: Record<string, unknown> = {}, config: { signal?: AbortSignal } = {}) =>
    publicRequest<Product[] | PaginatedResponse<Product>>('products/', { params, signal: config.signal }),
  getProduct: (slug: string) => publicRequest<Product>(`products/${encodeURIComponent(slug)}/`),
  getFacets: (params: Record<string, unknown> = {}) =>
    publicRequest<Record<string, unknown>>('catalog/facets/', { params }),
}

export const affiliateApi = {
  getProductOffers: (slug: string) =>
    publicRequest<{
      product?: Record<string, unknown>
      offers: AffiliateOffer[]
      disclosure?: string
    }>(`products/${encodeURIComponent(slug)}/offers/`),
  getStores: () => publicRequest<AffiliateStoreInfo[] | PaginatedResponse<AffiliateStoreInfo>>('affiliate/stores/'),
}

export const searchApi = {
  suggest: (query: string) =>
    publicRequest<{ products?: Product[]; categories?: Category[]; brands?: Brand[] }>('search/suggest/', {
      params: { q: query },
    }),
}

export const reviewsApi = {
  getProductReviews: (slug: string) =>
    publicRequest<{ results?: Array<Record<string, unknown>>; summary?: Record<number, number> } | Array<Record<string, unknown>>>(
      `products/${encodeURIComponent(slug)}/reviews/`
    ),
  submitReview: (slug: string, data: Record<string, unknown>) =>
    publicRequest<Record<string, unknown>>(`products/${encodeURIComponent(slug)}/reviews/`, {
      method: 'POST',
      body: data,
    }),
  voteHelpful: (reviewId: number | string) =>
    publicRequest<{ helpful_votes?: number }>(`reviews/${reviewId}/helpful/`, { method: 'POST' }),
  getProductQuestions: (slug: string) =>
    publicRequest<{ results?: Array<Record<string, unknown>> } | Array<Record<string, unknown>>>(
      `products/${encodeURIComponent(slug)}/questions/`
    ),
  submitQuestion: (slug: string, data: Record<string, unknown>) =>
    publicRequest<Record<string, unknown>>(`products/${encodeURIComponent(slug)}/questions/`, {
      method: 'POST',
      body: data,
    }),
}

export const blogApi = {
  list: (params: Record<string, unknown> = {}) =>
    publicRequest<BlogArticle[] | PaginatedResponse<BlogArticle>>('blog/', { params }),
  detail: (slug: string) =>
    publicRequest<BlogArticle>(`blog/${encodeURIComponent(slug)}/`),
}

export const seoPublicApi = {
  getMeta: (path: string) =>
    publicRequest<PublicSeoMetaPayload>('seo/meta/', { params: { path } }),
}
