import React, { useEffect, useState } from 'react'
import { GitBranch, Webhook, ShieldAlert, Play, RefreshCw, Plus, FileCode2 } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface WebhookItem {
  id: number
  name: string
  provider: string
  target_url: string
  events: string[]
  is_active: boolean
  trigger_count: number
}

interface BuildItem {
  id: number
  provider: string
  branch: string
  commit_sha: string
  event_type: string
  status: string
  retry_attempts_used: number
  test_run_id?: number
  created_at: string
}

interface QuarantineItem {
  id: number
  test_name: string
  flakiness_score: number
  fail_count: number
  pass_count: number
  retry_limit: number
  auto_retry_enabled: boolean
  status: string
  reason?: string
}

export function CIPipelinePage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [webhooks, setWebhooks] = useState<WebhookItem[]>([])
  const [builds, setBuilds] = useState<BuildItem[]>([])
  const [quarantine, setQuarantine] = useState<QuarantineItem[]>([])
  const [ghYaml, setGhYaml] = useState('')
  const [tab, setTab] = useState<'pipelines' | 'webhooks' | 'quarantine' | 'actions'>('pipelines')

  const [branch, setBranch] = useState('main')
  const [commitSha, setCommitSha] = useState('a1b2c3d4')
  const [retryLimit, setRetryLimit] = useState(1)
  const [whName, setWhName] = useState('')
  const [whUrl, setWhUrl] = useState('http://127.0.0.1:8000/api/v1/health')
  const [busy, setBusy] = useState(false)

  const loadAll = (pid: string) => {
    if (!pid) return
    apiRequest<WebhookItem[]>(`/ci/webhooks?project_id=${pid}`).then(setWebhooks).catch(() => {})
    apiRequest<BuildItem[]>(`/ci/pipelines?project_id=${pid}`).then(setBuilds).catch(() => {})
    apiRequest<QuarantineItem[]>(`/ci/quarantine?project_id=${pid}`).then(setQuarantine).catch(() => {})
    apiRequest<{ yaml: string }>(`/ci/github-actions/${pid}`).then((r) => setGhYaml(r.yaml)).catch(() => {})
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        loadAll(first)
      }
    })
  }, [])

  const triggerBuild = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusy(true)
    try {
      const b = await apiRequest<BuildItem>('/ci/pipelines/trigger', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          provider: 'github_actions',
          branch,
          commit_sha: commitSha,
          event_type: 'push',
          retry_limit: retryLimit,
        }),
      })
      toast(`CI Build #${b.id} ${b.status}`, b.status === 'passed' ? 'success' : 'error')
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Pipeline trigger failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const createWebhook = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId || !whName.trim()) return
    await apiRequest('/ci/webhooks', {
      method: 'POST',
      body: JSON.stringify({ project_id: Number(projectId), name: whName, provider: 'github', target_url: whUrl }),
    })
    toast('Webhook endpoint created', 'success')
    setWhName('')
    loadAll(projectId)
  }

  const syncFlaky = async () => {
    if (!projectId) return
    const items = await apiRequest<QuarantineItem[]>(`/ci/quarantine/sync/${projectId}`, { method: 'POST' })
    toast(`Synced ${items.length} flaky test entries`, 'success')
    loadAll(projectId)
  }

  const updateQStatus = async (id: number, status: string) => {
    await apiRequest(`/ci/quarantine/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    })
    toast(`Quarantine status → ${status}`, 'info')
    loadAll(projectId)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <GitBranch className="w-6 h-6 text-indigo-500" />
            CI/CD Pipelines, Webhooks & Flaky Quarantine
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            HMAC-signed webhooks, GitHub Actions YAML generator, retry-aware pipeline triggers, and flaky quarantine.
          </p>
        </div>
        <select
          className="input-field sm:w-64"
          value={projectId}
          onChange={(e) => {
            setProjectId(e.target.value)
            loadAll(e.target.value)
          }}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.key} — {p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          ['pipelines', 'CI Builds', GitBranch],
          ['webhooks', 'Webhooks', Webhook],
          ['quarantine', 'Flaky Quarantine', ShieldAlert],
          ['actions', 'GitHub Actions YAML', FileCode2],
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

      {tab === 'pipelines' && (
        <div className="space-y-4">
          <form onSubmit={triggerBuild} className="card p-5 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
            <div>
              <label className="block text-xs font-medium mb-1">Branch</label>
              <input className="input-field" value={branch} onChange={(e) => setBranch(e.target.value)} required />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Commit SHA</label>
              <input className="input-field font-mono" value={commitSha} onChange={(e) => setCommitSha(e.target.value)} required />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Max Auto Retries</label>
              <input
                type="number"
                min={0}
                max={5}
                className="input-field"
                value={retryLimit}
                onChange={(e) => setRetryLimit(Number(e.target.value))}
              />
            </div>
            <button type="submit" disabled={busy} className="btn-primary">
              <Play className="w-4 h-4" /> {busy ? 'Running...' : 'Trigger CI Build'}
            </button>
          </form>

          <div className="card overflow-hidden">
            <table className="w-full text-xs text-left">
              <thead className="uppercase text-slate-500 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-4 py-3">Build</th>
                  <th className="px-4 py-3">Branch / SHA</th>
                  <th className="px-4 py-3">Provider</th>
                  <th className="px-4 py-3">Retries Used</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {builds.map((b) => (
                  <tr key={b.id}>
                    <td className="px-4 py-3 font-bold">#{b.id}</td>
                    <td className="px-4 py-3 font-mono">
                      {b.branch} @ {b.commit_sha.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3">{b.provider}</td>
                    <td className="px-4 py-3">{b.retry_attempts_used}</td>
                    <td className="px-4 py-3">
                      <Badge label={b.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'webhooks' && (
        <div className="space-y-4">
          <form onSubmit={createWebhook} className="card p-5 flex flex-wrap gap-3 items-end">
            <div className="flex-1 min-w-[180px]">
              <label className="block text-xs font-medium mb-1">Webhook Name</label>
              <input className="input-field" value={whName} onChange={(e) => setWhName(e.target.value)} required />
            </div>
            <div className="flex-1 min-w-[240px]">
              <label className="block text-xs font-medium mb-1">Target URL</label>
              <input className="input-field" value={whUrl} onChange={(e) => setWhUrl(e.target.value)} required />
            </div>
            <button type="submit" className="btn-primary">
              <Plus className="w-4 h-4" /> Register Webhook
            </button>
          </form>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {webhooks.map((w) => (
              <div key={w.id} className="card p-4 text-xs space-y-1.5">
                <div className="flex justify-between font-bold">
                  <span>{w.name}</span>
                  <Badge label={w.is_active ? 'active' : 'closed'} />
                </div>
                <div className="font-mono text-slate-400 truncate">{w.target_url}</div>
                <div className="text-slate-400">Triggers: {w.trigger_count} · Events: {w.events.join(', ')}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'quarantine' && (
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-sm">Quarantined & Monitored Flaky Tests</h3>
            <button onClick={syncFlaky} className="btn-primary text-xs">
              <RefreshCw className="w-3.5 h-3.5" /> Sync from Failure History
            </button>
          </div>
          <div className="space-y-2.5 text-xs">
            {quarantine.map((q) => (
              <div key={q.id} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-mono font-bold">{q.test_name}</div>
                  <div className="text-slate-400">
                    Flakiness {Math.round(q.flakiness_score * 100)}% · {q.pass_count}P/{q.fail_count}F · Retry limit {q.retry_limit}
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge label={q.status} />
                  {q.status !== 'resolved' && (
                    <button onClick={() => updateQStatus(q.id, 'resolved')} className="btn-secondary py-1 px-2.5">
                      Mark Resolved
                    </button>
                  )}
                </div>
              </div>
            ))}
            {quarantine.length === 0 && <div className="text-slate-400">No quarantined tests yet. Click Sync to detect flaky patterns.</div>}
          </div>
        </div>
      )}

      {tab === 'actions' && (
        <div className="card p-5 space-y-3">
          <div className="text-xs font-semibold text-slate-400">.github/workflows/testforge-qa.yml</div>
          <pre className="p-4 rounded-xl bg-slate-950 text-slate-200 text-xs font-mono overflow-x-auto">
            {ghYaml}
          </pre>
        </div>
      )}
    </div>
  )
}
