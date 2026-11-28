export interface AdminUser {
  id: number
  username: string
  email?: string
  first_name?: string
  last_name?: string
  is_superuser?: boolean
  is_staff?: boolean
  role?: string
}

export interface PaginatedResponse<T> {
  count?: number
  next?: string | null
  previous?: string | null
  results: T[]
}
