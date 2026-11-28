import { onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { seoPublicApi } from '@/api'

/**
 * Dynamically updates <head> SEO tags (title, description, robots, canonical, OG, JSON-LD)
 * for any public route without breaking CSR/SSR parity.
 */
export function usePageSeo(sourceGetter = null, options = {}) {
  const { syncFromBackend = true } = options
  const route = useRoute()

  const managedMeta = new Map()
  let canonicalEl = null
  let originalCanonical = null
  let createdCanonical = false
  let jsonLdNodes = []

  function upsertMeta(selector, attrName, attrVal, createAttrs) {
    if (typeof document === 'undefined' || !attrVal) return
    let el = document.head.querySelector(selector)
    if (!el) {
      el = document.createElement('meta')
      Object.entries(createAttrs).forEach(([k, v]) => el.setAttribute(k, v))
      document.head.appendChild(el)
      managedMeta.set(el, null)
    } else if (!managedMeta.has(el)) {
      managedMeta.set(el, el.getAttribute(attrName))
    }
    el.setAttribute(attrName, attrVal)
  }

  function applySeoPayload(payload) {
    if (typeof document === 'undefined' || !payload) return
    if (payload.title) document.title = payload.title
    if (payload.description) {
      upsertMeta('meta[name="description"]', 'content', payload.description, { name: 'description' })
      upsertMeta('meta[property="og:description"]', 'content', payload.description, { property: 'og:description' })
    }
    if (payload.robots) {
      upsertMeta('meta[name="robots"]', 'content', payload.robots, { name: 'robots' })
    }
    if (payload.title) {
      upsertMeta('meta[property="og:title"]', 'content', payload.title, { property: 'og:title' })
    }
    if (payload.og_type) {
      upsertMeta('meta[property="og:type"]', 'content', payload.og_type, { property: 'og:type' })
    }
    if (payload.og_image) {
      upsertMeta('meta[property="og:image"]', 'content', payload.og_image, { property: 'og:image' })
    }

    const canonicalHref = payload.canonical || `${window.location.origin}${route.path}`
    if (!canonicalEl) {
      canonicalEl = document.head.querySelector('link[rel="canonical"]')
      if (canonicalEl) originalCanonical = canonicalEl.getAttribute('href')
      else {
        canonicalEl = document.createElement('link')
        canonicalEl.rel = 'canonical'
        document.head.appendChild(canonicalEl)
        createdCanonical = true
      }
    }
    canonicalEl.href = canonicalHref

    if (Array.isArray(payload.schemas)) {
      jsonLdNodes.forEach((n) => n.remove())
      jsonLdNodes = []
      payload.schemas.forEach((schema) => {
        const script = document.createElement('script')
        script.type = 'application/ld+json'
        script.dataset.routeSeo = 'true'
        script.textContent = JSON.stringify(schema)
        document.head.appendChild(script)
        jsonLdNodes.push(script)
      })
    }
  }

  async function refreshSeo() {
    if (typeof sourceGetter === 'function') {
      const localMeta = sourceGetter()
      if (localMeta) applySeoPayload(localMeta)
    }
    if (!syncFromBackend) return
    try {
      const { data } = await seoPublicApi.getMeta(route.path)
      applySeoPayload(data)
    } catch {
      // Keep local head metadata if SEO meta API is unreachable
    }
  }

  watch(() => route.fullPath, refreshSeo, { immediate: true })
  if (typeof sourceGetter === 'function') {
    watch(sourceGetter, (val) => val && applySeoPayload(val), { deep: true })
  }

  onUnmounted(() => {
    managedMeta.forEach((orig, el) => {
      if (orig === null) el.remove()
      else el.setAttribute('content', orig)
    })
    if (createdCanonical) canonicalEl?.remove()
    else if (canonicalEl && originalCanonical !== null) canonicalEl.href = originalCanonical
    jsonLdNodes.forEach((n) => n.remove())
  })

  return { refreshSeo, applySeoPayload }
}
