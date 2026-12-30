/** Typed fetch wrapper. The dev server proxies /api to the backend (see vite.config.ts). */

const BASE_URL = '/api'

export class ApiError extends Error {
  readonly status: number

  /** status 0 means the request never got an HTTP response (network failure). */
  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }

  get isNotFound() {
    return this.status === 404
  }

  get isUnavailable() {
    return this.status === 503
  }
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

/** `detail` is a string for HTTPException, or a list of {loc, msg} for FastAPI 422s. */
function formatDetail(detail: unknown): string | null {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const parts = detail.flatMap((entry): string[] => {
      if (!isRecord(entry) || typeof entry.msg !== 'string') return []
      const loc = Array.isArray(entry.loc)
        ? entry.loc.filter((p) => p !== 'body').join('.')
        : ''
      return [loc ? `${loc}: ${entry.msg}` : entry.msg]
    })
    return parts.length > 0 ? parts.join('; ') : null
  }
  return null
}

async function toApiError(response: Response): Promise<ApiError> {
  let message: string | null = null
  try {
    const body: unknown = await response.json()
    if (isRecord(body)) message = formatDetail(body.detail)
  } catch {
    // Non-JSON body (e.g. a proxy error page); fall back to the status text.
  }
  return new ApiError(
    response.status,
    message ?? (response.statusText || `Request failed (${response.status})`),
  )
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | undefined>
  signal?: AbortSignal
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, query, signal } = options
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value !== undefined && value !== '') params.set(key, String(value))
  }
  const qs = params.size > 0 ? `?${params}` : ''

  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}${qs}`, {
      method,
      signal,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch (error) {
    if (isAbortError(error)) throw error
    throw new ApiError(0, 'Cannot reach the server. Check that the API is running.')
  }

  if (!response.ok) throw await toApiError(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

/** A user-facing message for any thrown value. */
export function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 503) return `Service unavailable: ${error.message}`
    if (error.status === 502) return `The model call failed: ${error.message}`
    return error.message
  }
  return error instanceof Error ? error.message : 'Something went wrong'
}
