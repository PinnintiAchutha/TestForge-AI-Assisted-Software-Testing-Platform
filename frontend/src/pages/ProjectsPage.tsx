import React, { useEffect, useState } from 'react'
import { Plus, Users, Activity, History, FolderKanban, Trash2 } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project, TestRun, User } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'
import { Modal } from '../components/Modal'
import { LoadingState, EmptyState } from '../components/States'

interface ProjectMember {
  id: number
  user_id: number
  project_role: string
  full_name?: string
  email?: string
  role_name?: string
}

interface ProjectActivity {
  id: number
  actor_name?: string
  summary: string
  created_at: string
}

export function ProjectsPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [team, setTeam] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [selected, setSelected] = useState<Project | null>(null)
  const [members, setMembers] = useState<ProjectMember[]>([])
  const [activities, setActivities] = useState<ProjectActivity[]>([])
  const [history, setHistory] = useState<TestRun[]>([])
  const [detailTab, setDetailTab] = useState<'members' | 'activity' | 'history'>('members')

  const [form, setForm] = useState({
    name: '',
    key: '',
    description: '',
    repository_path: 'sample_projects/calculator_service',
    base_url: 'http://127.0.0.1:8000',
  })
  const [assignUserId, setAssignUserId] = useState('')
  const [assignRole, setAssignRole] = useState('contributor')

  const loadProjects = () => {
    setLoading(true)
    const q = search ? `?search=${encodeURIComponent(search)}` : ''
    apiRequest<Project[]>(`/projects${q}`)
      .then(setProjects)
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadProjects()
    apiRequest<User[]>('/auth/team-directory').then(setTeam).catch(() => {})
  }, [])

  const openDetails = async (p: Project) => {
    setSelected(p)
    const [m, a, h] = await Promise.all([
      apiRequest<ProjectMember[]>(`/projects/${p.id}/members`),
      apiRequest<ProjectActivity[]>(`/projects/${p.id}/activities`),
      apiRequest<TestRun[]>(`/projects/${p.id}/history`),
    ])
    setMembers(m)
    setActivities(a)
    setHistory(h)
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiRequest('/projects', { method: 'POST', body: JSON.stringify(form) })
      toast('Project created', 'success')
      setCreateOpen(false)
      setForm({ name: '', key: '', description: '', repository_path: '', base_url: '' })
      loadProjects()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create project', 'error')
    }
  }

  const handleAssignMember = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selected || !assignUserId) return
    try {
      await apiRequest(`/projects/${selected.id}/members`, {
        method: 'POST',
        body: JSON.stringify({ user_id: Number(assignUserId), project_role: assignRole }),
      })
      toast('Team member assigned', 'success')
      openDetails(selected)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to assign member', 'error')
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await apiRequest(`/projects/${id}`, { method: 'DELETE' })
      toast('Project deleted', 'info')
      if (selected?.id === id) setSelected(null)
      loadProjects()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Project Management</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Manage QA workspaces, team assignments, configurations, and project activity timelines.
          </p>
        </div>
        <button onClick={() => setCreateOpen(true)} className="btn-primary">
          <Plus className="w-4 h-4" /> New Project
        </button>
      </div>

      <div className="flex gap-3">
        <input
          className="input-field max-w-sm"
          placeholder="Search projects by name or key..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button onClick={loadProjects} className="btn-secondary">
          Search
        </button>
      </div>

      {loading ? (
        <LoadingState />
      ) : projects.length === 0 ? (
        <EmptyState
          icon={FolderKanban}
          title="No projects found"
          description="Create your first software testing project to organize requirements, cases, and runs."
          action={
            <button onClick={() => setCreateOpen(true)} className="btn-primary">
              Create Project
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {projects.map((p) => (
            <div key={p.id} className="card p-5 flex flex-col justify-between hover:border-indigo-500/50 transition-colors">
              <div>
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div>
                    <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-500">
                      {p.key}
                    </span>
                    <h3 className="text-base font-bold mt-2">{p.name}</h3>
                  </div>
                  <Badge label={p.status} />
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 mb-4">
                  {p.description || 'No description provided.'}
                </p>
              </div>

              <div>
                <div className="grid grid-cols-4 gap-2 text-center py-3 border-y border-slate-100 dark:border-slate-800 text-xs">
                  <div>
                    <div className="font-bold text-sm">{p.test_case_count}</div>
                    <div className="text-slate-400">Cases</div>
                  </div>
                  <div>
                    <div className="font-bold text-sm">{p.open_bug_count}</div>
                    <div className="text-slate-400">Bugs</div>
                  </div>
                  <div>
                    <div className="font-bold text-sm text-emerald-500">{p.pass_rate}%</div>
                    <div className="text-slate-400">Pass</div>
                  </div>
                  <div>
                    <div className="font-bold text-sm">{p.member_count}</div>
                    <div className="text-slate-400">Team</div>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-3">
                  <button onClick={() => openDetails(p)} className="text-xs font-semibold text-indigo-500 hover:underline">
                    Manage Team & Timeline →
                  </button>
                  <button
                    onClick={() => handleDelete(p.id)}
                    className="p-1.5 text-slate-400 hover:text-rose-500 rounded-lg"
                    title="Delete project"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Create Modal */}
      <Modal open={createOpen} title="Create Testing Project" onClose={() => setCreateOpen(false)}>
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <label className="block text-xs font-medium mb-1">Project Name</label>
              <input
                className="input-field"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Key (e.g. CORE)</label>
              <input
                className="input-field uppercase"
                value={form.key}
                onChange={(e) => setForm({ ...form, key: e.target.value.toUpperCase() })}
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Description</label>
            <textarea
              className="input-field"
              rows={3}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Local Repository Path</label>
              <input
                className="input-field"
                value={form.repository_path}
                onChange={(e) => setForm({ ...form, repository_path: e.target.value })}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Target Base URL</label>
              <input
                className="input-field"
                value={form.base_url}
                onChange={(e) => setForm({ ...form, base_url: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setCreateOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Create Project
            </button>
          </div>
        </form>
      </Modal>

      {/* Details Modal */}
      <Modal
        open={!!selected}
        title={selected ? `${selected.key} — ${selected.name}` : ''}
        onClose={() => setSelected(null)}
        maxWidth="max-w-3xl"
      >
        {selected && (
          <div className="space-y-4">
            <div className="flex gap-2 border-b border-slate-200 dark:border-slate-800 pb-2">
              <button
                onClick={() => setDetailTab('members')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${
                  detailTab === 'members' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                }`}
              >
                <Users className="w-3.5 h-3.5" /> Team Members ({members.length})
              </button>
              <button
                onClick={() => setDetailTab('activity')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${
                  detailTab === 'activity' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                }`}
              >
                <Activity className="w-3.5 h-3.5" /> Activity Timeline
              </button>
              <button
                onClick={() => setDetailTab('history')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center gap-1.5 ${
                  detailTab === 'history' ? 'bg-indigo-600 text-white' : 'text-slate-400'
                }`}
              >
                <History className="w-3.5 h-3.5" /> Testing History ({history.length})
              </button>
            </div>

            {detailTab === 'members' && (
              <div className="space-y-4">
                <form onSubmit={handleAssignMember} className="flex flex-wrap gap-2">
                  <select
                    className="input-field flex-1 min-w-[200px]"
                    value={assignUserId}
                    onChange={(e) => setAssignUserId(e.target.value)}
                    required
                  >
                    <option value="">Select user to assign...</option>
                    {team.map((u) => (
                      <option key={u.id} value={u.id}>
                        {u.full_name} ({u.role.display_name})
                      </option>
                    ))}
                  </select>
                  <select
                    className="input-field w-40"
                    value={assignRole}
                    onChange={(e) => setAssignRole(e.target.value)}
                  >
                    <option value="lead">Lead</option>
                    <option value="qa_engineer">QA Engineer</option>
                    <option value="developer">Developer</option>
                    <option value="contributor">Contributor</option>
                  </select>
                  <button type="submit" className="btn-primary">
                    Assign
                  </button>
                </form>

                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {members.map((m) => (
                    <div key={m.id} className="py-2.5 flex items-center justify-between text-sm">
                      <div>
                        <div className="font-medium">{m.full_name}</div>
                        <div className="text-xs text-slate-400">{m.email}</div>
                      </div>
                      <Badge label={m.project_role} />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {detailTab === 'activity' && (
              <div className="space-y-2.5 max-h-80 overflow-y-auto">
                {activities.map((a) => (
                  <div key={a.id} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 text-xs">
                    <div className="font-medium">{a.summary}</div>
                    <div className="text-slate-400 mt-1">
                      {a.actor_name} · {new Date(a.created_at).toLocaleString()}
                    </div>
                  </div>
                ))}
                {activities.length === 0 && <div className="text-sm text-slate-400">No activity recorded.</div>}
              </div>
            )}

            {detailTab === 'history' && (
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {history.map((run) => (
                  <div key={run.id} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                    <div>
                      <div className="font-semibold">{run.name}</div>
                      <div className="text-slate-400">{run.framework} · {run.duration_seconds}s</div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span>{run.passed_tests}/{run.total_tests} passed</span>
                      <Badge label={run.status} />
                    </div>
                  </div>
                ))}
                {history.length === 0 && <div className="text-sm text-slate-400">No test runs yet.</div>}
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
