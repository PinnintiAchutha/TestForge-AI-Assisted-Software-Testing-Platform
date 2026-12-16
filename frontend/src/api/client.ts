const API_BASE = '/api/v1'

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export function getStoredToken(): string | null {
  return localStorage.getItem('testforge_access_token')
}

export function setStoredTokens(access: string, refresh?: string) {
  localStorage.setItem('testforge_access_token', access)
  if (refresh) localStorage.setItem('testforge_refresh_token', refresh)
}

export function clearStoredTokens() {
  localStorage.removeItem('testforge_access_token')
  localStorage.removeItem('testforge_refresh_token')
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})

  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const errData = await res.json()
      msg = errData.detail || errData.message || msg
    } catch {
      // ignore non-json
    }
    throw new ApiError(msg, res.status)
  }

  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export async function downloadWithAuth(path: string, filename: string) {
  const token = getStoredToken()
  const res = await fetch(`${API_BASE}${path}`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) {
    throw new ApiError(`Download failed (${res.status})`, res.status)
  }
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
