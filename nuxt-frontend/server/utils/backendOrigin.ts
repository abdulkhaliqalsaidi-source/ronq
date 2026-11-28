/** Resolve Django origin URL cleanly for Nitro SSR and server proxy handlers. */
export function resolveBackendOrigin(): string {
  const config = useRuntimeConfig()
  const raw = String(
    config.apiBaseInternal ||
      process.env.NUXT_API_BASE_INTERNAL ||
      process.env.BACKEND_HOSTPORT ||
      process.env.BACKEND_PUBLIC_HOST ||
      ''
  ).trim()
  if (!raw) return 'http://127.0.0.1:8000'
  const withProto = /^https?:\/\//i.test(raw)
    ? raw
    : /^(localhost|127\.0\.0\.1|backend)(:\d+)?$/i.test(raw)
      ? `http://${raw}`
      : `https://${raw}`
  try {
    return new URL(withProto).origin
  } catch {
    return 'http://127.0.0.1:8000'
  }
}
