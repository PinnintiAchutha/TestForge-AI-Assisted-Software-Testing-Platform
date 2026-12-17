import React from 'react'

interface StatCardProps {
  label: string
  value: string | number
  delta?: string
  icon?: React.ComponentType<{ className?: string }>
  colorClass?: string
}

export function StatCard({
  label,
  value,
  delta,
  icon: Icon,
  colorClass = 'text-indigo-500',
}: StatCardProps) {
  return (
    <div className="card p-4 flex items-center justify-between">
      <div>
        <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</div>
        <div className="text-2xl font-bold mt-1">{value}</div>
        {delta && <div className="text-[11px] text-emerald-500 mt-0.5">{delta}</div>}
      </div>
      {Icon && (
        <div className={`p-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 ${colorClass}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  )
}
