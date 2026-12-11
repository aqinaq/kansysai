// Thin fetch wrapper for the KanSysAI API (BE-06: base URL /api/v1, JSON, error format { error: { code, message, details } }).
// The access token lives in memory only; the refresh token is an httpOnly cookie the browser sends itself.

export const API_BASE = import.meta.env.VITE_API_BASE ?? '/api/v1'

export type FieldErrors = Record<string, string>

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly details: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }

  // Field-level errors for forms (FR-05 AC4). Accepts the BE-06 format and FastAPI's default 422 body.
  get fieldErrors(): FieldErrors {
    const out: FieldErrors = {}
    const d = this.details as
      { field?: string } | Array<{ loc?: unknown[]; msg?: string }> | undefined
    if (Array.isArray(d)) {
      for (const item of d) {
        const field = item.loc?.[item.loc.length - 1]
        if (typeof field === 'string' && item.msg) out[field] = item.msg
      }
    } else if (d && typeof d.field === 'string') {
      out[d.field] = this.message
    }
    return out
  }
}

let accessToken: string | null = null
export const setAccessToken = (token: string | null) => {
  accessToken = token
}
export const getAccessToken = () => accessToken

type RequestOptions = Omit<RequestInit, 'body'> & { body?: unknown; retryOnUnauthorized?: boolean }

async function toApiError(res: Response): Promise<ApiError> {
  let body: unknown = null
  try {
    body = await res.json()
  } catch {
    // not JSON (e.g. a proxy error page)
  }
  const err = (body as { error?: { code?: string; message?: string; details?: unknown } } | null)
    ?.error
  if (err)
    return new ApiError(res.status, err.code ?? 'error', err.message ?? res.statusText, err.details)
  const detail = (body as { detail?: unknown } | null)?.detail
  if (res.status === 422 && Array.isArray(detail)) {
    return new ApiError(422, 'validation_error', 'Validation error', detail)
  }
  return new ApiError(res.status, 'error', typeof detail === 'string' ? detail : res.statusText)
}

let refreshing: Promise<boolean> | null = null

// One shared refresh at a time: the server rotates the refresh token on every use (FR-01 AC3),
// so two parallel refreshes with the same cookie would look like reuse and revoke the session.
export function refreshAccessToken(): Promise<boolean> {
  refreshing ??= fetch(`${API_BASE}/auth/refresh`, { method: 'POST', credentials: 'include' })
    .then(async (res) => {
      if (!res.ok) {
        setAccessToken(null)
        return false
      }
      const data = (await res.json()) as { access_token: string }
      setAccessToken(data.access_token)
      return true
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

export async function api<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, retryOnUnauthorized = true, headers, ...rest } = options
  const h = new Headers(headers)
  if (body !== undefined) h.set('Content-Type', 'application/json')
  if (accessToken) h.set('Authorization', `Bearer ${accessToken}`)

  const res = await fetch(`${API_BASE}${path}`, {
    ...rest,
    headers: h,
    credentials: 'include',
    body: body === undefined ? undefined : JSON.stringify(body),
  })

  if (res.status === 401 && retryOnUnauthorized && (await refreshAccessToken())) {
    return api<T>(path, { ...options, retryOnUnauthorized: false })
  }
  if (!res.ok) throw await toApiError(res)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}
