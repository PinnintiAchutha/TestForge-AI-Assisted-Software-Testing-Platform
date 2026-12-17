export function normalizeProjectKey(input: string): string {
  return input
    .trim()
    .toUpperCase()
    .replace(/[^A-Z0-9_-]/g, '')
    .slice(0, 24)
}

export function isValidHttpUrl(url: string): boolean {
  try {
    const parsed = new URL(url.trim())
    return parsed.protocol === 'http:' || parsed.protocol === 'https:'
  } catch {
    return false
  }
}

export function isValidJsonText(text: string): boolean {
  if (!text.trim()) return true
  try {
    JSON.parse(text)
    return true
  } catch {
    return false
  }
}

export function evaluatePasswordStrength(password: string): { strong: boolean; score: number } {
  let score = 0
  if (password.length >= 8) score += 25
  if (/[A-Z]/.test(password)) score += 25
  if (/[a-z]/.test(password)) score += 20
  if (/\d/.test(password)) score += 15
  if (/[^A-Za-z0-9\s]/.test(password)) score += 15
  return { strong: score >= 85 && password.length >= 8, score }
}
