import React, { useEffect, useState } from 'react'
import { Bug, Sparkles, Plus, MessageSquare, Paperclip, AlertTriangle } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { BugReport, Project, User } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'
import { Modal } from '../components/Modal'

interface AIAnalysis {
  total_failures_analyzed: number
  unique_failure_patterns: number
  recurring_patterns: {
    signature: string
    category: string
    recommended_severity: string
    occurrence_count: number
    affected_tests: string[]
    sample_error: string
    root_cause_suggestion: string
    debugging_steps: string[]
  }[]
  flaky_tests: {
    test_name: string
    total_runs: number
    passes: number
    failures: number
    state_transitions: number
    flakiness_score: number
    recommendation: string
  }[]
}

export function BugsPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [bugs, setBugs] = useState<BugReport[]>([])
  const [team, setTeam] = useState<User[]>([])
  const [selectedBug, setSelectedBug] = useState<BugReport | null>(null)
  const [aiAnalysis, setAiAnalysis] = useState<AIAnalysis | null>(null)
  const [tab, setTab] = useState<'tracker' | 'ai'>('tracker')
  const [createModal, setCreateModal] = useState(false)
  const [commentText, setCommentText] = useState('')

  const [form, setForm] = useState({
    title: '',
    description: '',
    steps_to_reproduce: '',
    severity: 'major',
    priority: 'high',
    assignee_id: '',
  })

  const loadBugs = (pid: string) => {
    if (!pid) return
    apiRequest<BugReport[]>(`/bugs?project_id=${pid}`).then((b) => {
      setBugs(b)
      if (selectedBug) {
        const refreshed = b.find((x) => x.id === selectedBug.id)
        if (refreshed) setSelectedBug(refreshed)
      }
    })
  }

  const runAIAnalysis = (pid: string) => {
    if (!pid) return
    apiRequest<AIAnalysis>(`/ai/analyze-bugs/${pid}`).then(setAiAnalysis).catch(() => {})
  }

  useEffect(() => {
    apiRequest<User[]>('/auth/team-directory').then(setTeam).catch(() => {})
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        loadBugs(first)
        runAIAnalysis(first)
      }
    })
  }, [])

  const handleCreateBug = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiRequest('/bugs', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          title: form.title,
          description: form.description,
          steps_to_reproduce: form.steps_to_reproduce,
          severity: form.severity,
          priority: form.priority,
          assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
        }),
      })
      toast('Bug report created with AI root-cause enrichment', 'success')
      setCreateModal(false)
      setForm({ title: '', description: '', steps_to_reproduce: '', severity: 'major', priority: 'high', assignee_id: '' })
      loadBugs(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create bug', 'error')
    }
  }

  const updateStatus = async (bugId: number, status: string) => {
    try {
      await apiRequest(`/bugs/${bugId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      })
      toast(`Status updated to ${status}`, 'success')
      loadBugs(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Status update failed', 'error')
    }
  }

  const addComment = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedBug || !commentText.trim()) return
    await apiRequest(`/bugs/${selectedBug.id}/comments`, {
      method: 'POST',
      body: JSON.stringify({ content: commentText }),
    })
    setCommentText('')
    loadBugs(projectId)
  }

  const uploadAttachment = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !selectedBug) return
    const fd = new FormData()
    fd.append('file', file)
    try {
      await apiRequest(`/bugs/${selectedBug.id}/attachments`, { method: 'POST', body: fd })
      toast('Attachment uploaded', 'success')
      loadBugs(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Upload failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Bug Tracking & AI Failure Analysis</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Full defect lifecycle, comments, attachments, duplicate detection, root-cause suggestions, and flaky test radar.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            className="input-field w-52"
            value={projectId}
            onChange={(e) => {
              setProjectId(e.target.value)
              setSelectedBug(null)
              loadBugs(e.target.value)
              runAIAnalysis(e.target.value)
            }}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
          <button onClick={() => setCreateModal(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> Report Bug
          </button>
        </div>
      </div>

      <div className="flex gap-2">
        <button
          onClick={() => setTab('tracker')}
          className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
            tab === 'tracker' ? 'bg-indigo-600 text-white' : 'btn-secondary'
          }`}
        >
          <Bug className="w-4 h-4" /> Bug Tracker ({bugs.length})
        </button>
        <button
          onClick={() => setTab('ai')}
          className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
            tab === 'ai' ? 'bg-indigo-600 text-white' : 'btn-secondary'
          }`}
        >
          <Sparkles className="w-4 h-4" /> AI Failure & Flaky Radar
        </button>
      </div>

      {tab === 'tracker' ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="space-y-3">
            {bugs.map((b) => (
              <button
                key={b.id}
                onClick={() => setSelectedBug(b)}
                className={`w-full text-left card p-4 transition-colors ${
                  selectedBug?.id === b.id ? 'border-indigo-500 ring-1 ring-indigo-500' : ''
                }`}
              >
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="font-mono font-bold text-indigo-500">{b.bug_key}</span>
                  <div className="flex gap-1.5">
                    <Badge label={b.severity} />
                    <Badge label={b.status} />
                  </div>
                </div>
                <div className="font-semibold text-sm">{b.title}</div>
                {b.is_flaky_suspected && (
                  <div className="text-[11px] text-amber-500 mt-1 flex items-center gap-1">
                    <AlertTriangle className="w-3 h-3" /> Suspected flaky failure
                  </div>
                )}
              </button>
            ))}
          </div>

          <div className="card p-5 lg:col-span-2">
            {selectedBug ? (
              <div className="space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-4">
                  <div>
                    <span className="text-xs font-mono font-bold text-indigo-500">{selectedBug.bug_key}</span>
                    <h2 className="text-lg font-bold mt-0.5">{selectedBug.title}</h2>
                  </div>
                  <select
                    className="input-field w-40"
                    value={selectedBug.status}
                    onChange={(e) => updateStatus(selectedBug.id, e.target.value)}
                  >
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                    <option value="verified">Verified</option>
                    <option value="closed">Closed</option>
                  </select>
                </div>

                <p className="text-sm text-slate-600 dark:text-slate-300 whitespace-pre-line">
                  {selectedBug.description}
                </p>

                {selectedBug.root_cause_suggestion && (
                  <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs space-y-2">
                    <div className="font-bold text-indigo-400 flex items-center gap-1.5">
                      <Sparkles className="w-4 h-4" /> AI Probable Root Cause & Debugging Steps
                    </div>
                    <p>{selectedBug.root_cause_suggestion}</p>
                    <ul className="list-disc pl-4 space-y-1 text-slate-400">
                      {selectedBug.debugging_steps.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-semibold uppercase text-slate-400">
                      Attachments ({selectedBug.attachments.length})
                    </span>
                    <label className="btn-secondary text-xs py-1 px-2.5 cursor-pointer">
                      <Paperclip className="w-3.5 h-3.5" /> Attach Log / Screenshot
                      <input type="file" className="hidden" onChange={uploadAttachment} />
                    </label>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {selectedBug.attachments.map((a) => (
                      <span key={a.id} className="text-xs px-2.5 py-1 rounded bg-slate-100 dark:bg-slate-800">
                        {a.filename}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="text-xs font-semibold uppercase text-slate-400 flex items-center gap-1.5">
                    <MessageSquare className="w-3.5 h-3.5" /> Comments ({selectedBug.comments.length})
                  </div>
                  <div className="space-y-2 max-h-44 overflow-y-auto">
                    {selectedBug.comments.map((c) => (
                      <div key={c.id} className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50 text-xs">
                        <div className="font-semibold">{c.author_name}</div>
                        <div className="mt-1">{c.content}</div>
                      </div>
                    ))}
                  </div>
                  <form onSubmit={addComment} className="flex gap-2">
                    <input
                      className="input-field"
                      placeholder="Add investigation note..."
                      value={commentText}
                      onChange={(e) => setCommentText(e.target.value)}
                    />
                    <button type="submit" className="btn-primary">
                      Post
                    </button>
                  </form>
                </div>
              </div>
            ) : (
              <div className="py-20 text-center text-sm text-slate-400">
                Select a bug report to inspect AI diagnostics, comments, and attachments.
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card p-5 space-y-4">
            <h3 className="font-bold text-sm">Recurring Failure Patterns ({aiAnalysis?.unique_failure_patterns ?? 0})</h3>
            {aiAnalysis?.recurring_patterns.map((p, i) => (
              <div key={i} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <Badge label={p.category} />
                  <span className="font-bold">{p.occurrence_count} occurrences</span>
                </div>
                <div className="font-mono text-rose-400 break-words">{p.sample_error}</div>
                <div className="text-slate-400">{p.root_cause_suggestion}</div>
              </div>
            ))}
            {(!aiAnalysis || aiAnalysis.recurring_patterns.length === 0) && (
              <div className="text-xs text-slate-400">No recurring failure clusters detected.</div>
            )}
          </div>

          <div className="card p-5 space-y-4">
            <h3 className="font-bold text-sm">Flaky Test Radar ({aiAnalysis?.flaky_tests.length ?? 0})</h3>
            {aiAnalysis?.flaky_tests.map((f, i) => (
              <div key={i} className="p-3.5 rounded-xl border border-amber-500/30 bg-amber-500/5 text-xs space-y-1.5">
                <div className="flex items-center justify-between font-semibold">
                  <span className="font-mono">{f.test_name}</span>
                  <span className="text-amber-500">Flakiness {Math.round(f.flakiness_score * 100)}%</span>
                </div>
                <div className="text-slate-400">
                  {f.passes} passes / {f.failures} failures across {f.total_runs} runs ({f.state_transitions} flip-flops)
                </div>
                <div>{f.recommendation}</div>
              </div>
            ))}
            {(!aiAnalysis || aiAnalysis.flaky_tests.length === 0) && (
              <div className="text-xs text-slate-400">No flaky test oscillations detected.</div>
            )}
          </div>
        </div>
      )}

      <Modal open={createModal} title="Report New Bug" onClose={() => setCreateModal(false)}>
        <form onSubmit={handleCreateBug} className="space-y-3">
          <input
            className="input-field"
            placeholder="Bug Title"
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            required
          />
          <textarea
            className="input-field"
            rows={4}
            placeholder="Detailed description & observed behavior"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            required
          />
          <div className="grid grid-cols-3 gap-2">
            <select
              className="input-field"
              value={form.severity}
              onChange={(e) => setForm({ ...form, severity: e.target.value })}
            >
              <option value="blocker">Blocker</option>
              <option value="critical">Critical</option>
              <option value="major">Major</option>
              <option value="minor">Minor</option>
            </select>
            <select
              className="input-field"
              value={form.priority}
              onChange={(e) => setForm({ ...form, priority: e.target.value })}
            >
              <option value="urgent">Urgent</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
            <select
              className="input-field"
              value={form.assignee_id}
              onChange={(e) => setForm({ ...form, assignee_id: e.target.value })}
            >
              <option value="">Unassigned</option>
              {team.map((u) => (
                <option key={u.id} value={u.id}>
                  {u.full_name}
                </option>
              ))}
            </select>
          </div>
          <button type="submit" className="btn-primary w-full">
            Submit Bug Report
          </button>
        </form>
      </Modal>
    </div>
  )
}
