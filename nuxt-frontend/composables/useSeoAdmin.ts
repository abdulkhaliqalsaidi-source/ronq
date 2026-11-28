import { ref, shallowRef } from 'vue'
import type { SeoOverviewResponse } from '~/types/seo'
import { seoAdminApi } from './useAdminApi'

export function useSeoAdmin() {
  const unreadCount = useState<number>('seo-admin-unread-count', () => 0)
  const criticalUnreadCount = useState<number>('seo-admin-critical-unread-count', () => 0)
  const overviewData = useState<SeoOverviewResponse | null>('seo-admin-overview-data', () => null)

  const loadingOverview = shallowRef(false)
  const actionError = shallowRef('')
  const actionNotice = shallowRef('')

  async function refreshNotificationBadge() {
    try {
      const { data } = await seoAdminApi.notifications.badge()
      unreadCount.value = Number((data as Record<string, unknown>)?.unread_count || 0)
      criticalUnreadCount.value = Number((data as Record<string, unknown>)?.critical_unread_count || 0)
    } catch {
      // Ignore badge polling failures silently
    }
  }

  async function fetchOverview() {
    loadingOverview.value = true
    actionError.value = ''
    try {
      const { data } = await seoAdminApi.getOverview()
      const typed = data as unknown as SeoOverviewResponse
      overviewData.value = typed
      if (typed?.alerts_summary) {
        unreadCount.value = Number(typed.alerts_summary.unread_notifications || 0)
        criticalUnreadCount.value = Number(typed.alerts_summary.by_severity?.critical || 0)
      }
      return typed
    } catch (err) {
      const msg = (err as { userMessage?: string })?.userMessage
      actionError.value = msg || 'تعذر تحميل ملخص SEO.'
      return null
    } finally {
      loadingOverview.value = false
    }
  }

  function severityColor(sev: string): string {
    return ({ critical: 'error', high: 'deep-orange', medium: 'warning', low: 'info', info: 'primary' } as Record<string, string>)[sev] || 'grey'
  }

  function severityLabel(sev: string): string {
    return ({ critical: 'حرج', high: 'عالي', medium: 'متوسط', low: 'منخفض', info: 'معلومة' } as Record<string, string>)[sev] || sev
  }

  function statusLabel(status: string): string {
    return ({
      new: 'جديد',
      in_progress: 'قيد المعالجة',
      resolved: 'تم الحل',
      ignored: 'متجاهل',
      needs_manual_review: 'يحتاج مراجعة يدوية',
      pending: 'بانتظار الموافقة',
      applied: 'تم التطبيق',
      rejected: 'مرفوض',
      needs_review: 'مراجعة بشرية',
    } as Record<string, string>)[status] || status
  }

  function formatDateTime(iso: string | null | undefined): string {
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
