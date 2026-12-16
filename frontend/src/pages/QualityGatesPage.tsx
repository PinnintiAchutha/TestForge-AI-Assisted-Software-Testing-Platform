import React, { useEffect, useState } from 'react'
import { ShieldAlert, CheckCircle2, XCircle, Clock, Users } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project } from '../types'
import { Badge } from '../components/Badge'

interface GateEval {
  verdict: string
  passed_rules: number
  total_rules: number
  checks: { rule: string; label: string; actual: number; threshold: string; passed: boolean }[]
}

interface BugSla {
  total_bugs: number
  open_bugs: number
  resolved_bugs: number
  mttr_hours: number
  sla_breached_count: number
  sla_at_risk_count: number
  breached_bugs: { bug_key: string; title: string; severity: string; age_hours: number; sla_hours: number }[]
  aging_buckets: Record<string, number>
}

interface WorkloadItem {
  user_id: number
  full_name: string
  project_role: string
  open_assigned_bugs: number
  resolved_bugs: number
  authored_test_cases: number
  triggered_test_runs: number
}

export function QualityGatesPage() {
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [gate, setGate] = useState<GateEval | null>(null)
  const [sla, setSla] = useState<BugSla | null>(null)
  const [workload, setWorkload] = useState<WorkloadItem[]>([])

  const loadAll = (pid: string) => {
    if (!pid) return
    apiRequest<GateEval>(`/quality-gates/evaluate/${pid}`, { method: 'POST' }).then(setGate).catch(() => {})
    apiRequest<BugSla>(`/quality-gates/bug-sla/${pid}`).then(setSla).catch(() => {})
    apiRequest<WorkloadItem[]>(`/quality-gates/team-workload/${pid}`).then(setWorkload).catch(() => {})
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

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <ShieldAlert className="w-6 h-6 text-indigo-500" />
            Release Quality Gates, SLA & Team Workload
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Release readiness checks, defect SLA compliance & MTTR analytics, and team collaboration workload.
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

      {gate && (
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-bold text-base">Release Quality Gate Verdict</h3>
              <p className="text-xs text-slate-400">
                {gate.passed_rules} of {gate.total_rules} enterprise release criteria met
              </p>
            </div>
            <span
              className={`px-3.5 py-1 rounded-full text-xs font-bold ${
                gate.verdict === 'PASSED'
                  ? 'bg-emerald-500/15 text-emerald-500'
                  : gate.verdict === 'FAILED'
                  ? 'bg-rose-500/15 text-rose-500'
                  : 'bg-amber-500/15 text-amber-500'
              }`}
            >
              {gate.verdict}
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-5 gap-3 text-xs">
            {gate.checks.map((c) => (
              <div key={c.rule} className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">{c.label}</span>
                  {c.passed ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
                  ) : (
                    <XCircle className="w-4 h-4 text-rose-500 shrink-0" />
                  )}
                </div>
                <div className="text-lg font-bold">{c.actual}</div>
                <div className="text-slate-400">Target: {c.threshold}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {sla && (
          <div className="card p-5 space-y-4">
            <h3 className="font-bold text-sm flex items-center gap-2">
              <Clock className="w-4 h-4 text-indigo-500" /> Bug SLA Compliance & Aging
            </h3>
            <div className="grid grid-cols-3 gap-3 text-center text-xs">
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                <div className="text-slate-400">MTTR</div>
                <div className="text-lg font-bold">{sla.mttr_hours}h</div>
              </div>
              <div className="p-3 rounded-lg bg-rose-500/10">
                <div className="text-rose-400">SLA Breached</div>
                <div className="text-lg font-bold text-rose-500">{sla.sla_breached_count}</div>
              </div>
              <div className="p-3 rounded-lg bg-amber-500/10">
                <div className="text-amber-400">At Risk (≥75%)</div>
                <div className="text-lg font-bold text-amber-500">{sla.sla_at_risk_count}</div>
              </div>
            </div>
            <div className="flex gap-2 text-xs">
              {Object.entries(sla.aging_buckets).map(([bucket, count]) => (
                <div key={bucket} className="flex-1 p-2 rounded border border-slate-200 dark:border-slate-800 text-center">
                  <div className="text-slate-400">{bucket}</div>
                  <div className="font-bold">{count}</div>
                </div>
              ))}
            </div>
            {sla.breached_bugs.map((b) => (
              <div key={b.bug_key} className="p-2.5 rounded-lg border border-rose-500/30 bg-rose-500/5 text-xs flex justify-between">
                <span>
                  <span className="font-mono font-bold text-rose-500 mr-1.5">{b.bug_key}</span>
                  {b.title}
                </span>
                <span className="text-rose-400">
                  {b.age_hours}h / {b.sla_hours}h
                </span>
              </div>
            ))}
          </div>
        )}

        <div className="card p-5 space-y-4">
          <h3 className="font-bold text-sm flex items-center gap-2">
            <Users className="w-4 h-4 text-indigo-500" /> Team Workload & Contribution
          </h3>
          <div className="divide-y divide-slate-100 dark:divide-slate-800 text-xs">
            {workload.map((w) => (
              <div key={w.user_id} className="py-2.5 flex items-center justify-between">
                <div>
                  <div className="font-semibold">{w.full_name}</div>
                  <Badge label={w.project_role} />
                </div>
                <div className="flex gap-4 text-right">
                  <div>
                    <div className="font-bold text-amber-500">{w.open_assigned_bugs}</div>
                    <div className="text-slate-400">Open Bugs</div>
                  </div>
                  <div>
                    <div className="font-bold text-emerald-500">{w.authored_test_cases}</div>
                    <div className="text-slate-400">Test Cases</div>
                  </div>
                  <div>
                    <div className="font-bold text-indigo-500">{w.triggered_test_runs}</div>
                    <div className="text-slate-400">Runs</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
