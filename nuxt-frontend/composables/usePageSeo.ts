import { computed, ref } from 'vue'
import type { PublicSeoMetaPayload } from '~/types/seo'
import { seoPublicApi } from './useApi'

export interface LocalSeoSource {
  title?: string
  description?: string
  robots?: string
  canonical?: string
  og_type?: string
  og_image?: string
  schemas?: Record<string, unknown>[]
}

export interface UsePageSeoOptions {
  syncFromBackend?: boolean
}

/**
 * SSR-first head management via Nuxt useSeoMeta + useHead.
 * Merges local route/model metadata with authoritative Django PublicSeoMetaView metadata
 * so title, description, canonical, robots, OG, and JSON-LD appear in initial SSR HTML.
 */
export function usePageSeo(
  sourceGetter: (() => LocalSeoSource | null | undefined) | null = null,
  options: UsePageSeoOptions = {}
) {
  const { syncFromBackend = true } = options
  const route = useRoute()
  const config = useRuntimeConfig()
  const backendMeta = ref<PublicSeoMetaPayload | null>(null)

  const defaultOrigin = computed(() => {
    const configured = String(config.public.siteUrl || '').replace(/\/$/, '')
    if (configured) return configured
    if (import.meta.client && typeof window !== 'undefined') return window.location.origin
    return 'http://localhost:3000'
  })

  const mergedMeta = computed(() => {
    const local = typeof sourceGetter === 'function' ? sourceGetter() || {} : {}
    const remote = backendMeta.value
    const path = route.path || '/'
    const canonical =
      (remote?.canonical && remote.canonical.trim()) ||
      (local.canonical && local.canonical.trim()) ||
      `${defaultOrigin.value}${path}`

    const title =
      (remote?.found && remote.title) ||
      local.title ||
      String(config.public.siteName || 'رَوْنَق — Rawnaq Beauty')

    const description =
      (remote?.found && remote.description) ||
      local.description ||
      'دليل الجمال والعطور والمكياج الأول لمقارنة عروض المتاجر الشريكة بأفضل الأسعار.'

    const robots =
      (remote?.found && remote.robots) ||
      local.robots ||
      'index, follow'

    const ogType = (remote?.found && remote.og_type) || local.og_type || 'website'
    const ogImage = (remote?.found && remote.og_image) || local.og_image || `${defaultOrigin.value}/pwa-512x512.png`
    const schemas =
      (remote?.found && Array.isArray(remote.schemas) && remote.schemas.length > 0 && remote.schemas) ||
      (Array.isArray(local.schemas) ? local.schemas : [])

    return { title, description, robots, canonical, ogType, ogImage, schemas }
  })

  useSeoMeta({
    title: () => mergedMeta.value.title,
    description: () => mergedMeta.value.description,
    robots: () => mergedMeta.value.robots,
    ogTitle: () => mergedMeta.value.title,
    ogDescription: () => mergedMeta.value.description,
    ogType: () => mergedMeta.value.ogType as 'website' | 'article',
    ogImage: () => mergedMeta.value.ogImage,
    ogUrl: () => mergedMeta.value.canonical,
    twitterCard: 'summary_large_image',
    twitterTitle: () => mergedMeta.value.title,
    twitterDescription: () => mergedMeta.value.description,
  })

  useHead({
    link: () => [{ rel: 'canonical', href: mergedMeta.value.canonical }],
    script: () =>
      mergedMeta.value.schemas.map((schema, index) => ({
        key: `route-jsonld-${index}`,
        type: 'application/ld+json',
        innerHTML: JSON.stringify(schema),
      })),
  })

  async function refreshSeo() {
    if (!syncFromBackend) return null
    try {
      const { data } = await seoPublicApi.getMeta(route.path)
      backendMeta.value = data
      return data
    } catch {
      return null
    }
  }

  return {
    backendMeta,
    mergedMeta,
    refreshSeo,
  }
}
