export function buildQueryString(params: Record<string, string | number | boolean | undefined | null>): string {
  const sp = new URLSearchParams()
  for (const [key, val] of Object.entries(params)) {
    if (val === undefined || val === null || val === '') continue
    sp.set(key, String(val))
  }
  const qs = sp.toString()
  return qs ? `?${qs}` : ''
}
