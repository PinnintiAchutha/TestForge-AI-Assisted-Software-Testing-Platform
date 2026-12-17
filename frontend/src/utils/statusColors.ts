export const SEVERITY_COLORS: Record<string, string> = {
  blocker: '#dc2626',
  critical: '#ef4444',
  major: '#f59e0b',
  minor: '#6366f1',
  trivial: '#64748b',
}

export function getSeverityColor(severity: string): string {
  return SEVERITY_COLORS[severity.toLowerCase()] || '#64748b'
}

export function getPassRateTone(passRate: number): 'success' | 'warning' | 'danger' {
  if (passRate >= 90) return 'success'
  if (passRate >= 70) return 'warning'
  return 'danger'
}
