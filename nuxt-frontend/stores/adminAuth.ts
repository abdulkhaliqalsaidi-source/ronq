import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ADMIN_ACCESS_KEY, ADMIN_REFRESH_KEY, adminAuthApi } from '~/composables/useAdminApi'

export interface AdminUserProfile {
  id: number
  username: string
  email?: string
  first_name?: string
  last_name?: string
  is_superuser?: boolean
  roles?: string[]
  permissions?: string[]
}

export const useAdminAuthStore = defineStore('adminAuth', () => {
  const user = ref<AdminUserProfile | null>(null)
  const loading = ref(false)
  const initialized = ref(false)

  const isAuthenticated = computed(() => {
    if (!import.meta.client) return false
    return Boolean(user.value && window.localStorage.getItem(ADMIN_ACCESS_KEY))
  })
  const roles = computed(() => user.value?.roles || [])
  const permissions = computed(() => user.value?.permissions || [])

  function hasPermission(perm: string): boolean {
    if (!user.value) return false
    if (user.value.is_superuser) return true
    return permissions.value.includes(perm)
  }

  async function login(username: string, password: string) {
    loading.value = true
    try {
      const { data } = await adminAuthApi.login(username, password)
      const payload = data as { access: string; refresh: string; user: AdminUserProfile }
      if (import.meta.client) {
        window.localStorage.setItem(ADMIN_ACCESS_KEY, payload.access)
        window.localStorage.setItem(ADMIN_REFRESH_KEY, payload.refresh)
      }
      user.value = payload.user
      initialized.value = true
      return payload.user
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    if (!import.meta.client || !window.localStorage.getItem(ADMIN_ACCESS_KEY)) {
      user.value = null
      initialized.value = true
      return null
    }
    try {
      const { data } = await adminAuthApi.me()
      user.value = data as unknown as AdminUserProfile
      return user.value
    } catch {
      logout()
      return null
    } finally {
      initialized.value = true
    }
  }

  function logout() {
    if (import.meta.client) {
      window.localStorage.removeItem(ADMIN_ACCESS_KEY)
      window.localStorage.removeItem(ADMIN_REFRESH_KEY)
    }
    user.value = null
  }

  return {
    user,
    loading,
    initialized,
    isAuthenticated,
    roles,
    permissions,
    hasPermission,
    login,
    fetchMe,
    logout,
  }
})
