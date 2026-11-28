import { defineEventHandler, proxyRequest } from 'h3'
import { resolveBackendOrigin } from '../../utils/backendOrigin'

export default defineEventHandler((event) => {
  const origin = resolveBackendOrigin()
  return proxyRequest(event, `${origin}${event.path}`, {
    fetchOptions: { redirect: 'manual' },
  })
})
