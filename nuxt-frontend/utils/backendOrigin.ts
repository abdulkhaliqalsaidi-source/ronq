export interface BackendOriginOptions {
  isRender?: boolean
  allowRenderPrivateNetwork?: boolean
}

const DEFAULT_INTERNAL_ORIGIN = 'http://127.0.0.1:8000'

function isTruthEnv(value?: string): boolean {
  return /^(1|true|yes)$/i.test(String(value || '').trim())
}

function isUsableRawTarget(value?: string): string {
  const trimmed = String(value || '').trim()
  if (!trimmed || /^https?:\/\/(\/|$)/i.test(trimmed)) return ''
  return trimmed
}

/** Normalize host or URL into a backend origin, upgrading blocked Render Free internal hosts. */
export function normalizeBackendOrigin(
  rawValue?: string,
  options: BackendOriginOptions = {}
): string {
  const raw = isUsableRawTarget(rawValue)
  if (!raw) return DEFAULT_INTERNAL_ORIGIN

  const hasProto = /^https?:\/\//i.test(raw)
  const preParsed = hasProto
    ? raw
    : /^(localhost|127\.0\.0\.1|backend)(:\d+)?(\/|$)/i.test(raw)
      ? `http://${raw}`
      : `https://${raw}`

  try {
    const parsed = new URL(preParsed)
    const host = parsed.hostname
    const isSingleLabelRenderService =
      Boolean(host) &&
      !host.includes('.') &&
      !/^(localhost|backend)$/i.test(host)

    // Render Free web services cannot receive inbound private-network traffic (`<service>:<port>`).
    if (options.isRender && !options.allowRenderPrivateNetwork && isSingleLabelRenderService) {
      return `https://${host}.onrender.com`
    }

    if (!hasProto && isSingleLabelRenderService && options.allowRenderPrivateNetwork) {
      return `http://${parsed.host}`
    }

    return parsed.origin
  } catch {
    return DEFAULT_INTERNAL_ORIGIN
  }
}

/** Resolve Django backend origin from Nuxt runtime config and environment variables. */
export function resolveEnvBackendOrigin(
  runtimeApiBaseInternal?: string,
  env: Record<string, string | undefined> = typeof process !== 'undefined' ? process.env : {}
): string {
  const isRender = Boolean(String(env.RENDER || '').trim())
  const allowRenderPrivateNetwork = isTruthEnv(env.RENDER_PRIVATE_NETWORK)
  const runtimeVal = isUsableRawTarget(runtimeApiBaseInternal)
  const isRuntimeDefault =
    !runtimeVal ||
    runtimeVal === `${DEFAULT_INTERNAL_ORIGIN}/api/v1` ||
    runtimeVal === DEFAULT_INTERNAL_ORIGIN

  const candidate =
    isUsableRawTarget(env.BACKEND_PUBLIC_URL) ||
    isUsableRawTarget(env.NUXT_API_BASE_INTERNAL) ||
    (!isRuntimeDefault ? runtimeVal : '') ||
    isUsableRawTarget(env.BACKEND_PUBLIC_HOST) ||
    isUsableRawTarget(env.BACKEND_HOSTPORT) ||
    runtimeVal

  return normalizeBackendOrigin(candidate, { isRender, allowRenderPrivateNetwork })
}
