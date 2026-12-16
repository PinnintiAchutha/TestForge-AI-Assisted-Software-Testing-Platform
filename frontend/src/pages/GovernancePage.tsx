import React, { useEffect, useState } from 'react'
import { Shield, KeyRound, Lock, Download, Plus, UserCheck } from 'lucide-react'
import { apiRequest, downloadWithAuth } from '../api/client'
import type { Project, Role, User } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface PermItem {
  id: number
  code: string
  name: string
  module: string
}

interface SecurityEv {
  id: number
  event_type: string
  severity: string
  summary: string
  created_at: string
}

interface SessionItem {
  id: number
  user_id: number
  session_uid: string
  ip_address?: string
  is_revoked: boolean
  created_at: string
}

export function GovernancePage() {
  const { toast } = useUI()
  const [roles, setRoles] = useState<Role[]>([])
  const [perms, setPerms] = useState<PermItem[]>([])
  const [events, setEvents] = useState<SecurityEv[]>([])
  const [sessions, setSessions] = useState<SessionItem[]>([])
  const [projects, setProjects] = useState<Project[]>([])
  const [team, setTeam] = useState<User[]>([])
  const [tab, setTab] = useState<'roles' | 'acl' | 'sessions' | 'events'>('roles')

  const [newRoleName, setNewRoleName] = useState('')
  const [newRoleDisplay, setNewRoleDisplay] = useState('')
  const [selectedPerms, setSelectedPerms] = useState<string[]>(['projects:read', 'test_cases:read'])

  const [aclProjId, setAclProjId] = useState('')
  const [aclUserId, setAclUserId] = useState('')
  const [aclGrant, setAclGrant] = useState('execution:run')

  const loadAll = () => {
    apiRequest<Role[]>('/governance/roles').then(setRoles).catch(() => {})
    apiRequest<PermItem[]>('/governance/permissions').then(setPerms).catch(() => {})
    apiRequest<SecurityEv[]>('/governance/security-events').then(setEvents).catch(() => {})
    apiRequest<SessionItem[]>('/governance/sessions').then(setSessions).catch(() => {})
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0 && !aclProjId) setAclProjId(String(p[0].id))
    }).catch(() => {})
    apiRequest<User[]>('/auth/team-directory').then((u) => {
      setTeam(u)
      if (u.length > 0 && !aclUserId) setAclUserId(String(u[0].id))
    }).catch(() => {})
  }

  useEffect(loadAll, [])

  const createCustomRole = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiRequest('/governance/roles', {
        method: 'POST',
        body: JSON.stringify({
          name: newRoleName,
          display_name: newRoleDisplay,
          permission_codes: selectedPerms,
        }),
      })
      toast(`Custom role '${newRoleDisplay}' created`, 'success')
      setNewRoleName('')
      setNewRoleDisplay('')
      loadAll()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Role creation failed', 'error')
    }
  }

  const toggleRolePerm = async (role: Role, code: string) => {
    const existing = role.permissions.map((p) => p.code)
    const updated = existing.includes(code)
      ? existing.filter((c) => c !== code)
      : [...existing, code]
    try {
      await apiRequest(`/governance/roles/${role.id}/permissions`, {
        method: 'PATCH',
        body: JSON.stringify({ permission_codes: updated }),
      })
      toast(`Updated permissions for ${role.display_name}`, 'success')
      loadAll()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const saveProjectAcl = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!aclProjId || !aclUserId) return
    await apiRequest('/governance/project-acl', {
      method: 'POST',
      body: JSON.stringify({
        project_id: Number(aclProjId),
        user_id: Number(aclUserId),
        granted_permissions: aclGrant.split(',').map((s) => s.trim()).filter(Boolean),
        revoked_permissions: [],
      }),
    })
    toast('Project ACL override saved', 'success')
    loadAll()
  }

  const revokeSession = async (id: number) => {
    await apiRequest(`/governance/sessions/${id}/revoke`, { method: 'POST' })
    toast('Session revoked', 'info')
    loadAll()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Shield className="w-6 h-6 text-indigo-500" />
            RBAC & Security Governance
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Custom roles, permission matrix editor, project-level ACL overrides, session control, and PDF/CSV audit export.
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => downloadWithAuth('/governance/audit-export?format=csv', 'security_audit.csv')}
            className="btn-secondary"
          >
            <Download className="w-4 h-4" /> Audit CSV
          </button>
          <button
            onClick={() => downloadWithAuth('/governance/audit-export?format=pdf', 'security_audit.pdf')}
            className="btn-primary"
          >
            <Download className="w-4 h-4" /> Audit PDF
          </button>
        </div>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          ['roles', 'Roles & Permissions', KeyRound],
          ['acl', 'Project ACL Overrides', UserCheck],
          ['sessions', 'Active Sessions', Lock],
          ['events', 'Security Events', Shield],
        ].map(([id, label, Icon]) => {
          const Ic = Icon as React.ComponentType<{ className?: string }>
          return (
            <button
              key={id as string}
              onClick={() => setTab(id as typeof tab)}
              className={`px-3.5 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
                tab === id ? 'bg-indigo-600 text-white' : 'btn-secondary'
              }`}
            >
              <Ic className="w-4 h-4" /> {label as string}
            </button>
          )
        })}
      </div>

      {tab === 'roles' && (
        <div className="space-y-6">
          <form onSubmit={createCustomRole} className="card p-5 space-y-3">
            <h3 className="font-bold text-sm">Create Custom Role</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <input
                className="input-field"
                placeholder="Role key (e.g. security_auditor)"
                value={newRoleName}
                onChange={(e) => setNewRoleName(e.target.value)}
                required
              />
              <input
                className="input-field"
                placeholder="Display Name (e.g. Security Auditor)"
                value={newRoleDisplay}
                onChange={(e) => setNewRoleDisplay(e.target.value)}
                required
              />
              <button type="submit" className="btn-primary">
                <Plus className="w-4 h-4" /> Create Role
              </button>
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              {perms.map((p) => (
                <label key={p.code} className="flex items-center gap-1.5 px-2 py-1 rounded border border-slate-200 dark:border-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedPerms.includes(p.code)}
                    onChange={(e) =>
                      setSelectedPerms((prev) =>
                        e.target.checked ? [...prev, p.code] : prev.filter((x) => x !== p.code)
                      )
                    }
                  />
                  <span className="font-mono">{p.code}</span>
                </label>
              ))}
            </div>
          </form>

          <div className="card p-5 overflow-x-auto">
            <h3 className="font-bold text-sm mb-3">Live Permission Matrix</h3>
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2 pr-4">Permission</th>
                  {roles.map((r) => (
                    <th key={r.id} className="py-2 px-3 text-center">
                      {r.display_name}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {perms.map((p) => (
                  <tr key={p.code}>
                    <td className="py-2 pr-4 font-mono">{p.code}</td>
                    {roles.map((r) => {
                      const has = r.permissions.some((rp) => rp.code === p.code)
                      return (
                        <td key={r.id} className="py-2 px-3 text-center">
                          <input
                            type="checkbox"
                            checked={has}
                            onChange={() => toggleRolePerm(r, p.code)}
                          />
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'acl' && (
        <form onSubmit={saveProjectAcl} className="card p-5 space-y-4 max-w-xl">
          <h3 className="font-bold text-sm">Project-Level Permission Override</h3>
          <select className="input-field" value={aclProjId} onChange={(e) => setAclProjId(e.target.value)}>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
          <select className="input-field" value={aclUserId} onChange={(e) => setAclUserId(e.target.value)}>
            {team.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name} ({u.role.display_name})
              </option>
            ))}
          </select>
          <input
            className="input-field font-mono text-xs"
            placeholder="Granted permission codes (comma-separated)"
            value={aclGrant}
            onChange={(e) => setAclGrant(e.target.value)}
          />
          <button type="submit" className="btn-primary">
            Apply ACL Override
          </button>
        </form>
      )}

      {tab === 'sessions' && (
        <div className="card p-5 space-y-2 text-xs">
          {sessions.map((s) => (
            <div key={s.id} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <div>
                <div className="font-mono font-bold">{s.session_uid}</div>
                <div className="text-slate-400">User #{s.user_id} · IP {s.ip_address || 'local'}</div>
              </div>
              <div className="flex items-center gap-2">
                <Badge label={s.is_revoked ? 'closed' : 'active'} />
                {!s.is_revoked && (
                  <button onClick={() => revokeSession(s.id)} className="btn-secondary py-1 px-2.5">
                    Revoke
                  </button>
                )}
              </div>
            </div>
          ))}
          {sessions.length === 0 && <div className="text-slate-400">No active sessions registered yet.</div>}
        </div>
      )}

      {tab === 'events' && (
        <div className="card p-5 space-y-2 text-xs max-h-[500px] overflow-y-auto">
          {events.map((ev) => (
            <div key={ev.id} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex justify-between gap-3">
              <div>
                <div className="font-semibold">{ev.summary}</div>
                <div className="text-slate-400 mt-0.5">{ev.event_type} · {new Date(ev.created_at).toLocaleString()}</div>
              </div>
              <Badge label={ev.severity} />
            </div>
          ))}
          {events.length === 0 && <div className="text-slate-400">No security events recorded yet.</div>}
        </div>
      )}
    </div>
  )
}
