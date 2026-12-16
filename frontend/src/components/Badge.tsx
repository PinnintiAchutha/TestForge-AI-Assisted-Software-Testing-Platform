import React from 'react'

const COLOR_MAP: Record<string, string> = {
  passed: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  completed: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  active: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  resolved: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  verified: 'bg-teal-500/15 text-teal-600 dark:text-teal-400 border-teal-500/30',
  closed: 'bg-slate-500/15 text-slate-600 dark:text-slate-400 border-slate-500/30',
  failed: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  error: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  blocker: 'bg-rose-600/20 text-rose-600 dark:text-rose-300 border-rose-500/40',
  critical: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  urgent: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30',
  high: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  major: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  open: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  in_progress: 'bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30',
  running: 'bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30',
  queued: 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 border-indigo-500/30',
  medium: 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 border-indigo-500/30',
  skipped: 'bg-slate-500/15 text-slate-500 dark:text-slate-400 border-slate-500/30',
  low: 'bg-slate-500/15 text-slate-500 dark:text-slate-400 border-slate-500/30',
  minor: 'bg-slate-500/15 text-slate-500 dark:text-slate-400 border-slate-500/30',
}

export function Badge({ label }: { label: string }) {
  const key = label.toLowerCase()
  const cls =
    COLOR_MAP[key] ||
    'bg-slate-500/15 text-slate-600 dark:text-slate-300 border-slate-500/30'
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border capitalize ${cls}`}
    >
      {label.replace(/_/g, ' ')}
    </span>
  )
}
