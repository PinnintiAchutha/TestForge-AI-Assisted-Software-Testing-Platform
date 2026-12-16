import React, { useEffect, useState } from 'react'
import { Bell, CheckCheck } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { NotificationItem } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface Prefs {
  on_execution_complete: boolean
  on_test_failure: boolean
  on_bug_assigned: boolean
  on_project_activity: boolean
}

export function NotificationsPage() {
  const { toast } = useUI()
  const [items, setItems] = useState<NotificationItem[]>([])
  const [prefs, setPrefs] = useState<Prefs | null>(null)

  const load = () => {
    apiRequest<NotificationItem[]>('/notifications').then(setItems).catch(() => {})
    apiRequest<Prefs>('/notifications/preferences').then(setPrefs).catch(() => {})
  }

  useEffect(load, [])

  const markAllRead = async () => {
    await apiRequest('/notifications/read-all', { method: 'POST' })
    toast('All notifications marked as read', 'success')
    load()
  }

  const togglePref = async (key: keyof Prefs) => {
    if (!prefs) return
    const updated = await apiRequest<Prefs>('/notifications/preferences', {
      method: 'PATCH',
      body: JSON.stringify({ [key]: !prefs[key] }),
    })
    setPrefs(updated)
    toast('Notification preference updated', 'success')
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Notifications & Preferences</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Execution alerts, failure notifications, bug assignments, and preference controls.
          </p>
        </div>
        <button onClick={markAllRead} className="btn-secondary">
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5 lg:col-span-2 divide-y divide-slate-100 dark:divide-slate-800">
          {items.map((n) => (
            <div key={n.id} className={`py-3.5 flex items-start justify-between gap-3 ${!n.is_read ? 'opacity-100' : 'opacity-70'}`}>
              <div className="flex items-start gap-3">
                <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-500 mt-0.5">
                  <Bell className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-sm font-semibold">{n.title}</div>
                  <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{n.message}</div>
                  <div className="text-[11px] text-slate-400 mt-1">{new Date(n.created_at).toLocaleString()}</div>
                </div>
              </div>
              <Badge label={n.category} />
            </div>
          ))}
          {items.length === 0 && <div className="py-10 text-center text-sm text-slate-400">No notifications.</div>}
        </div>

        <div className="card p-5 space-y-4 h-fit">
          <h3 className="font-semibold text-sm">Alert Preferences</h3>
          {prefs && (
            <div className="space-y-3 text-sm">
              {[
                ['on_execution_complete', 'Test Execution Completion'],
                ['on_test_failure', 'Failed Test Alerts'],
                ['on_bug_assigned', 'Bug Assignment Alerts'],
                ['on_project_activity', 'Project Activity Updates'],
              ].map(([key, label]) => (
                <label key={key} className="flex items-center justify-between cursor-pointer">
                  <span className="text-xs">{label}</span>
                  <input
                    type="checkbox"
                    checked={prefs[key as keyof Prefs]}
                    onChange={() => togglePref(key as keyof Prefs)}
                  />
                </label>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
