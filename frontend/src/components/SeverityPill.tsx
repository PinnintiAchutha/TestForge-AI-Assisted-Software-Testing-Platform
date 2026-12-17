import React from 'react'

type SeverityLevel = 'critical' | 'high' | 'medium' | 'low' | string

interface SeverityPillProps {
  severity: SeverityLevel
  compact?: boolean
}

const SEVERITY_STYLES: Record<string, string> = {
  critical: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  high: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  medium: 'bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30',
  low: 'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/30',
}

export function SeverityPill({ severity, compact = false }: SeverityPillProps) {
  const key = (severity || 'low').toLowerCase()
  const style = SEVERITY_STYLES[key] || SEVERITY_STYLES.low
  return (
    <span
      data-testid="severity-pill"
      className={`inline-flex items-center border rounded-full font-semibold uppercase tracking-wide ${
        compact ? 'px-2 py-0.5 text-[10px]' : 'px-2.5 py-0.5 text-xs'
      } ${style}`}
    >
      {key}
    </span>
  )
}
