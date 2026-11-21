import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ADMIN_ACCESS_KEY, ADMIN_REFRESH_KEY, adminAuthApi } from '@/api/admin'

export const useAdminAuthStore = defineStore('adminAuth', () => {
  const user = ref(null)
  const loading = ref(false)
  const initialized = ref(false)

  const isAuthenticated = computed(() => Boolean(user.value && localStorage.getItem(ADMIN_ACCESS_KEY)))
  const roles = computed(() => user.value?.roles || [])
  const permissions = computed(() => user.value?.permissions || [])

  function hasPermission(perm) {
    if (!user.value) return false
    if (user.value.is_superuser) return true
    return permissions.value.includes(perm)
  }

  async function login(username, password) {
    loading.value = true
    try {
      const { data } = await adminAuthApi.login(username, password)
      localStorage.setItem(ADMIN_ACCESS_KEY, data.access)
      localStorage.setItem(ADMIN_REFRESH_KEY, data.refresh)
      user.value = data.user
      initialized.value = true
      return data.user
    } finally {
      loading.value = false
    }
  }

  async function fetchMe() {
    if (!localStorage.getItem(ADMIN_ACCESS_KEY)) {
      user.value = null
      initialized.value = true
      return null
    }
    try {
      const { data } = await adminAuthApi.me()
      user.value = data
      return data
    } catch {
      logout()
      return null
    } finally {
      initialized.value = true
    }
  }

  function logout() {
    localStorage.removeItem(ADMIN_ACCESS_KEY)
    localStorage.removeItem(ADMIN_REFRESH_KEY)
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

