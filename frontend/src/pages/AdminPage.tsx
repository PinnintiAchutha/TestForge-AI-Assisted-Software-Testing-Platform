import React, { useEffect, useState } from 'react'
import { Users, Shield, Activity, Database, Sliders } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { User } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface AuditEntry {
  id: number
  username?: string
  action: string
  resource_type: string
  resource_id?: string
  created_at: string
}

interface SystemHealth {
  status: string
  database: { engine: string; status: string; latency_ms: number }
  system: { os: string; python_version: string; cpu_percent: number; memory_used_percent: number }
  celery_enabled: boolean
}

interface SysConfig {
  id: number
  key: string
  value: string
  description?: string
}

export function AdminPage() {
  const { toast } = useUI()
  const [users, setUsers] = useState<User[]>([])
  const [audits, setAudits] = useState<AuditEntry[]>([])
  const [configs, setConfigs] = useState<SysConfig[]>([])
  const [health, setHealth] = useState<SystemHealth | null>(null)
  const [stats, setStats] = useState<Record<string, number>>({})
  const [tab, setTab] = useState<'users' | 'audit' | 'config' | 'health'>('users')

  const loadAll = () => {
    apiRequest<User[]>('/admin/users').then(setUsers).catch(() => {})
    apiRequest<AuditEntry[]>('/admin/audit-logs').then(setAudits).catch(() => {})
    apiRequest<SysConfig[]>('/admin/configs').then(setConfigs).catch(() => {})
    apiRequest<SystemHealth>('/admin/health').then(setHealth).catch(() => {})
    apiRequest<Record<string, number>>('/admin/stats').then(setStats).catch(() => {})
  }

  useEffect(loadAll, [])

  const toggleUserActive = async (u: User) => {
    await apiRequest(`/admin/users/${u.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active: !u.is_active }),
    })
    toast(`User ${u.username} ${u.is_active ? 'disabled' : 'enabled'}`, 'info')
    loadAll()
  }

  const updateConfig = async (key: string, value: string) => {
    await apiRequest(`/admin/configs/${encodeURIComponent(key)}`, {
      method: 'PATCH',
      body: JSON.stringify({ value }),
    })
    toast(`Updated ${key}`, 'success')
    loadAll()
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">System Administration</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          User & role governance, audit logs, database health, system configuration, and usage metrics.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          ['users', 'Users & Roles', Users],
          ['audit', 'Audit Logs', Activity],
          ['config', 'System Config', Sliders],
          ['health', 'DB Health & Stats', Database],
        ].map(([id, label, Icon]) => {
          const Ic = Icon as React.ComponentType<{ className?: string }>
          return (
            <button
              key={id as string}
              onClick={() => setTab(id as 'users' | 'audit' | 'config' | 'health')}
              className={`px-3.5 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
                tab === id ? 'bg-indigo-600 text-white' : 'btn-secondary'
              }`}
            >
              <Ic className="w-4 h-4" /> {label as string}
            </button>
          )
        })}
      </div>

      {tab === 'users' && (
        <div className="card overflow-hidden">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{u.full_name}</div>
                    <div className="text-xs text-slate-400">{u.email}</div>
                  </td>
                  <td className="px-4 py-3">
                    <Badge label={u.role.display_name} />
                  </td>
                  <td className="px-4 py-3">
                    <Badge label={u.is_active ? 'active' : 'closed'} />
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button onClick={() => toggleUserActive(u)} className="btn-secondary py-1 px-2.5 text-xs">
                      {u.is_active ? 'Disable' : 'Enable'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'audit' && (
        <div className="card p-5 space-y-2 max-h-[500px] overflow-y-auto text-xs">
          {audits.map((a) => (
            <div key={a.id} className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 flex justify-between">
              <div>
                <span className="font-mono font-bold text-indigo-500">{a.action}</span> ·{' '}
                <span>{a.username || 'system'}</span> ·{' '}
                <span className="text-slate-400">
                  {a.resource_type} #{a.resource_id}
                </span>
              </div>
              <span className="text-slate-400">{new Date(a.created_at).toLocaleString()}</span>
            </div>
          ))}
        </div>
      )}

      {tab === 'config' && (
        <div className="card p-5 space-y-3">
          {configs.map((c) => (
            <div key={c.id} className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3 rounded-lg border border-slate-200 dark:border-slate-800">
              <div>
                <div className="font-mono text-xs font-bold">{c.key}</div>
                <div className="text-xs text-slate-400">{c.description}</div>
              </div>
              <div className="flex gap-2">
                <input
                  defaultValue={c.value}
                  id={`cfg-${c.id}`}
                  className="input-field w-40"
                />
                <button
                  onClick={() => {
                    const el = document.getElementById(`cfg-${c.id}`) as HTMLInputElement
                    if (el) updateConfig(c.key, el.value)
                  }}
                  className="btn-primary text-xs"
                >
                  Save
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'health' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {health && (
            <div className="card p-5 space-y-2 text-sm">
              <h3 className="font-bold flex items-center gap-2">
                <Shield className="w-4 h-4 text-emerald-500" /> Infrastructure Health
              </h3>
              <div>DB Engine: {health.database.engine} ({health.database.latency_ms}ms)</div>
              <div>OS / Python: {health.system.os} · Python {health.system.python_version}</div>
              <div>CPU Usage: {health.system.cpu_percent}% · Memory: {health.system.memory_used_percent}%</div>
            </div>
          )}
          <div className="card p-5 space-y-2 text-sm">
            <h3 className="font-bold">Application Usage Statistics</h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {Object.entries(stats).map(([k, v]) => (
                <div key={k} className="p-2 rounded bg-slate-50 dark:bg-slate-800/50 flex justify-between">
                  <span className="capitalize">{k.replace(/_/g, ' ')}</span>
                  <span className="font-bold">{v}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
