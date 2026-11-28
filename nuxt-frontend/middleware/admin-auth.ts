import { ADMIN_ACCESS_KEY } from '~/composables/useAdminApi'
import { useAdminAuthStore } from '~/stores/adminAuth'

export default defineNuxtRouteMiddleware(async (to) => {
  if (!import.meta.client) return

  const adminAuth = useAdminAuthStore()

  if (!adminAuth.initialized && window.localStorage.getItem(ADMIN_ACCESS_KEY)) {
    await adminAuth.fetchMe()
  }

  if (to.path === '/dashboard/login') {
    if (adminAuth.isAuthenticated) {
      return navigateTo('/dashboard')
    }
    return
  }

  if (!adminAuth.isAuthenticated) {
    return navigateTo({
      path: '/dashboard/login',
      query: { redirect: to.fullPath },
    })
  }

  const requiredPermission = (to.meta.requiredPerm || to.meta.permission) as string | undefined
  if (requiredPermission && !adminAuth.hasPermission(requiredPermission)) {
    return navigateTo('/dashboard')
  }
})
