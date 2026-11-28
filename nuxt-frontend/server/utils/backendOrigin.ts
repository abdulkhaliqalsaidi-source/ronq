import { resolveEnvBackendOrigin } from '../../utils/backendOrigin'

/** Resolve Django origin URL cleanly for Nitro SSR and server proxy handlers. */
export function resolveBackendOrigin(): string {
  const config = useRuntimeConfig()
  return resolveEnvBackendOrigin(config.apiBaseInternal)
}
