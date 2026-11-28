export interface PublicSeoMetaPayload {
  found: boolean
  status_code?: number
  page_type?: string
  path?: string
  title?: string
  description?: string
  robots?: string
  canonical?: string
  og_type?: string
  og_image?: string
  schemas?: Record<string, unknown>[]
  affiliate_disclosure_text?: string
}

export type SeoSeverity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export type SeoAlertStatus = 'new' | 'in_progress' | 'resolved' | 'ignored' | 'needs_manual_review'
export type SeoRecommendationStatus = 'pending' | 'applied' | 'rejected' | 'needs_review'

export interface SeoOverviewResponse {
  counts: {
    indexable_pages: number
    products: number
    categories: number
    articles: number
    static_pages: number
  }
  issues: {
    missing_seo_title: number
    missing_meta_description: number
    canonical_issues: number
    duplicate_content: number
    structured_data_errors: number
    broken_links: number
    missing_h1: number
    images_missing_alt: number
    thin_content: number
  }
  alerts_summary?: {
    open_total: number
    total_open?: number
    unread_notifications: number
    pending_recommendations?: number
    by_severity: Record<string, number>
  }
  integrations: {
    sitemap: Record<string, unknown>
    robots: Record<string, unknown>
    gsc: Record<string, unknown>
    cwv: Record<string, unknown>
  }
  latest_scan?: Record<string, unknown> | null
  history_chart?: Array<Record<string, unknown>>
  [key: string]: unknown
}

export interface SeoAlertItem {
  id: number
  title: string
  issue_type: string
  severity: SeoSeverity
  status: SeoAlertStatus
  page_url: string
  page_type?: string
  detected_at: string
  last_seen_at?: string
  resolved_at?: string | null
  description: string
  cause?: string
  seo_impact?: string
  suggested_fix?: string
  affected_components?: string
  evidence?: Record<string, unknown>
}

export interface SeoNotificationItem {
  id: number
  title: string
  message: string
  severity: SeoSeverity
  is_read: boolean
  created_at: string
  alert_id?: number | null
  page_url?: string
}

export interface SeoRecommendationItem {
  id: number
  title: string
  target_type: string
  target_id: number
  target_label?: string
  status: SeoRecommendationStatus
  priority?: string
  proposed_changes: Record<string, unknown>
  rationale?: string
  data_basis?: Record<string, unknown>
  created_at: string
}
