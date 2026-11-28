import { ref, shallowRef } from 'vue'
import { seoAdminApi } from '@/api/seoAdmin'

const unreadCount = shallowRef(0)
const criticalUnreadCount = shallowRef(0)
const overviewData = ref(null)

export function useSeoAdmin() {
  const loadingOverview = shallowRef(false)
  const actionError = shallowRef('')
  const actionNotice = shallowRef('')

  async function refreshNotificationBadge() {
    try {
      const { data } = await seoAdminApi.notifications.badge()
      unreadCount.value = Number(data?.unread_count || 0)
      criticalUnreadCount.value = Number(data?.critical_unread_count || 0)
    } catch {
      // Ignore badge polling failures silently
    }
  }

  async function fetchOverview() {
    loadingOverview.value = true
    actionError.value = ''
    try {
      const { data } = await seoAdminApi.getOverview()
      overviewData.value = data
      if (data?.alerts_summary) {
        unreadCount.value = Number(data.alerts_summary.unread_notifications || 0)
        criticalUnreadCount.value = Number(data.alerts_summary.by_severity?.critical || 0)
      }
      return data
    } catch (err) {
      actionError.value = err?.userMessage || 'تعذر تحميل ملخص SEO.'
      return null
    } finally {
      loadingOverview.value = false
    }
  }

  function severityColor(sev) {
    return { critical: 'error', high: 'deep-orange', medium: 'warning', low: 'info', info: 'primary' }[sev] || 'grey'
  }

  function severityLabel(sev) {
    return { critical: 'حرج', high: 'عالي', medium: 'متوسط', low: 'منخفض', info: 'معلومة' }[sev] || sev
  }

  function statusLabel(status) {
    return {
      new: 'جديد',
      in_progress: 'قيد المعالجة',
      resolved: 'تم الحل',
      ignored: 'متجاهل',
      needs_manual_review: 'يحتاج مراجعة يدوية',
      pending: 'بانتظار الموافقة',
      applied: 'تم التطبيق',
      rejected: 'مرفوض',
      needs_review: 'مراجعة بشرية',
    }[status] || status
  }

  function formatDateTime(iso) {
    if (!iso) return '—'
    const d = new Date(iso)
    return Number.isNaN(d.getTime()) ? '—' : d.toLocaleString('ar-SA', { dateStyle: 'medium', timeStyle: 'short' })
  }

  return {
    unreadCount,
    criticalUnreadCount,
    overviewData,
    loadingOverview,
    actionError,
    actionNotice,
    refreshNotificationBadge,
    fetchOverview,
    severityColor,
    severityLabel,
    statusLabel,
    formatDateTime,
  }
}
