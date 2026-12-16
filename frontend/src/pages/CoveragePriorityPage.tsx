import React, { useEffect, useState } from 'react'
import { ShieldCheck, Play, ListOrdered, AlertCircle, BrainCircuit, Clock } from 'lucide-react'
import { ResponsiveContainer, LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts'
import { apiRequest } from '../api/client'
import type { CoverageReport, Project } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface PrioritizedTest {
  test_case_id: number
  code: string
  title: string
  category: string
  priority: string
  priority_score: number
  execution_tier: string
  factors: Record<string, number>
}

interface FailurePrediction {
  test_case_id: number
  code: string
  title: string
  failure_probability: number
  risk_tier: string
  estimated_duration_ms: number
  top_drivers: string[]
}

interface HotspotItem {
  category: string
  test_cases: number
  failures: number
  open_bugs: number
  hotspot_risk_index: number
}

export function CoveragePriorityPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [targetPath, setTargetPath] = useState('sample_projects/calculator_service')
  const [reports, setReports] = useState<CoverageReport[]>([])
  const [changedModules, setChangedModules] = useState('auth, transfer, tax')
  const [prioritized, setPrioritized] = useState<PrioritizedTest[]>([])
  const [predictions, setPredictions] = useState<FailurePrediction[]>([])
  const [modelUsed, setModelUsed] = useState('')
  const [hotspots, setHotspots] = useState<HotspotItem[]>([])
  const [budgetSeconds, setBudgetSeconds] = useState(0.5)
  const [suitePlan, setSuitePlan] = useState<{
    selected_count: number
    deferred_count: number
    estimated_runtime_seconds: number
    risk_coverage_percentage: number
    selected_tests: FailurePrediction[]
  } | null>(null)
  const [busyCov, setBusyCov] = useState(false)
  const [busyPrio, setBusyPrio] = useState(false)
  const [busyMl, setBusyMl] = useState(false)

  const loadCoverage = (pid: string) => {
    apiRequest<CoverageReport[]>(`/coverage/project/${pid}`).then(setReports).catch(() => {})
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        if (p[0].repository_path) setTargetPath(p[0].repository_path)
        loadCoverage(first)
      }
    })
  }, [])

  const runCoverage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusyCov(true)
    try {
      const rep = await apiRequest<CoverageReport>('/coverage/analyze', {
        method: 'POST',
        body: JSON.stringify({ project_id: Number(projectId), target_path: targetPath }),
      })
      toast(`Coverage analyzed: ${rep.line_coverage}% line / ${rep.branch_coverage}% branch`, 'success')
      loadCoverage(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Coverage run failed', 'error')
    } finally {
      setBusyCov(false)
    }
  }

  const runPrioritization = async () => {
    if (!projectId) return
    setBusyPrio(true)
    try {
      const mods = changedModules
        .split(',')
        .map((m) => m.trim())
        .filter(Boolean)
      const res = await apiRequest<{ prioritized_tests: PrioritizedTest[] }>('/ai/prioritize-tests', {
        method: 'POST',
        body: JSON.stringify({ project_id: Number(projectId), changed_modules: mods }),
      })
      setPrioritized(res.prioritized_tests)
      toast(`Ranked ${res.prioritized_tests.length} tests by execution risk`, 'success')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Prioritization failed', 'error')
    } finally {
      setBusyPrio(false)
    }
  }

  const runMlPrediction = async () => {
    if (!projectId) return
    setBusyMl(true)
    try {
      const mods = changedModules
        .split(',')
        .map((m) => m.trim())
        .filter(Boolean)
      const [predRes, hsRes, optRes] = await Promise.all([
        apiRequest<{ model_used: string; predictions: FailurePrediction[] }>('/ai/predict-failures', {
          method: 'POST',
          body: JSON.stringify({ project_id: Number(projectId), changed_modules: mods }),
        }),
        apiRequest<{ hotspots: HotspotItem[] }>(`/ai/defect-hotspots/${projectId}`),
        apiRequest<{
          selected_count: number
          deferred_count: number
          estimated_runtime_seconds: number
          risk_coverage_percentage: number
          selected_tests: FailurePrediction[]
        }>(`/ai/optimize-suite?project_id=${projectId}&max_duration_seconds=${budgetSeconds}`, {
          method: 'POST',
        }),
      ])
      setPredictions(predRes.predictions)
      setModelUsed(predRes.model_used)
      setHotspots(hsRes.hotspots)
      setSuitePlan(optRes)
      toast(`ML prediction complete (${predRes.model_used})`, 'success')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'ML prediction failed', 'error')
    } finally {
      setBusyMl(false)
    }
  }

  const latest = reports[0]
  const trendData = [...reports].reverse().map((r, i) => ({
    name: `#${i + 1}`,
    line: r.line_coverage,
    branch: r.branch_coverage,
  }))

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Coverage Analyzer & Intelligent Prioritization</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Execute coverage.py branch analysis and rank test cases using multi-factor AI risk scoring.
          </p>
        </div>
        <select
          className="input-field sm:w-64"
          value={projectId}
          onChange={(e) => {
            setProjectId(e.target.value)
            const p = projects.find((x) => String(x.id) === e.target.value)
            if (p?.repository_path) setTargetPath(p.repository_path)
            loadCoverage(e.target.value)
          }}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.key} — {p.name}
            </option>
          ))}
        </select>
      </div>

      {/* Coverage Section */}
      <div className="card p-5 space-y-5">
        <form onSubmit={runCoverage} className="flex flex-col sm:flex-row gap-3 items-end">
          <div className="flex-1 w-full">
            <label className="block text-xs font-medium mb-1">Local Target Module Path (coverage.py)</label>
            <input
              className="input-field"
              value={targetPath}
              onChange={(e) => setTargetPath(e.target.value)}
              required
            />
          </div>
          <button type="submit" disabled={busyCov} className="btn-primary">
            <ShieldCheck className="w-4 h-4" />
            {busyCov ? 'Analyzing...' : 'Run coverage.py Analysis'}
          </button>
        </form>

        {latest && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3">
                <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
                  <div className="text-xs text-slate-400">Line Coverage</div>
                  <div className="text-2xl font-bold text-emerald-500">{latest.line_coverage}%</div>
                </div>
                <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
                  <div className="text-xs text-slate-400">Branch Coverage</div>
                  <div className="text-2xl font-bold text-indigo-500">{latest.branch_coverage}%</div>
                </div>
              </div>
              <div className="text-xs space-y-1.5">
                <div className="font-semibold text-slate-400 uppercase">Recommendations</div>
                {latest.recommendations.map((rec, i) => (
                  <div key={i} className="flex items-start gap-1.5">
                    <AlertCircle className="w-3.5 h-3.5 text-amber-500 shrink-0 mt-0.5" />
                    <span>{rec}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase text-slate-400">Module Breakdown</div>
              {latest.module_breakdown.map((m) => (
                <div key={m.module} className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span className="font-mono">{m.module}</span>
                    <span>{m.line_coverage}%</span>
                  </div>
                  <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 mt-1.5 overflow-hidden">
                    <div
                      className="h-full bg-emerald-500"
                      style={{ width: `${Math.min(100, m.line_coverage)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="h-52">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="line" stroke="#10b981" strokeWidth={2} name="Line %" />
                  <Line type="monotone" dataKey="branch" stroke="#6366f1" strokeWidth={2} name="Branch %" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>

      {/* Intelligent Test Prioritization */}
      <div className="card p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div className="flex-1">
            <h3 className="font-bold text-base flex items-center gap-2 mb-1">
              <ListOrdered className="w-5 h-5 text-indigo-500" />
              Intelligent Test Prioritization Engine
            </h3>
            <label className="block text-xs text-slate-400 mb-1">
              Recently Modified Modules (comma-separated)
            </label>
            <input
              className="input-field"
              value={changedModules}
              onChange={(e) => setChangedModules(e.target.value)}
            />
          </div>
          <button onClick={runPrioritization} disabled={busyPrio} className="btn-primary">
            <Play className="w-4 h-4" />
            {busyPrio ? 'Scoring...' : 'Compute Priority Order'}
          </button>
        </div>

        {prioritized.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="uppercase text-slate-500 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2.5 pr-3">Rank</th>
                  <th className="py-2.5 pr-3">Code</th>
                  <th className="py-2.5 pr-3">Test Case</th>
                  <th className="py-2.5 pr-3">Risk Score</th>
                  <th className="py-2.5 pr-3">Execution Tier</th>
                  <th className="py-2.5">Top Drivers</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {prioritized.map((t, idx) => (
                  <tr key={t.test_case_id}>
                    <td className="py-2.5 pr-3 font-bold">#{idx + 1}</td>
                    <td className="py-2.5 pr-3 font-mono text-indigo-500">{t.code}</td>
                    <td className="py-2.5 pr-3 font-medium">{t.title}</td>
                    <td className="py-2.5 pr-3 font-bold text-emerald-500">{t.priority_score}</td>
                    <td className="py-2.5 pr-3">
                      <Badge label={t.execution_tier} />
                    </td>
                    <td className="py-2.5 text-slate-400">
                      FailRisk {t.factors.historical_failure_risk}% · Impact {t.factors.business_impact}% · Change{' '}
                      {t.factors.code_change_relevance}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ML Failure Prediction & Time-Budgeted Suite Optimizer */}
      <div className="card p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
          <div>
            <h3 className="font-bold text-base flex items-center gap-2">
              <BrainCircuit className="w-5 h-5 text-indigo-500" />
              ML Failure Prediction & CI Suite Optimizer
            </h3>
            <p className="text-xs text-slate-400">
              Predicts failure probabilities using local scikit-learn ensemble and selects optimal tests for your CI time budget.
            </p>
          </div>
          <div className="flex items-end gap-2">
            <div>
              <label className="block text-xs text-slate-400 mb-1 flex items-center gap-1">
                <Clock className="w-3 h-3" /> CI Budget (s)
              </label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                className="input-field w-28"
                value={budgetSeconds}
                onChange={(e) => setBudgetSeconds(Number(e.target.value))}
              />
            </div>
            <button onClick={runMlPrediction} disabled={busyMl} className="btn-primary">
              <BrainCircuit className="w-4 h-4" />
              {busyMl ? 'Predicting...' : 'Predict & Optimize'}
            </button>
          </div>
        </div>

        {predictions.length > 0 && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-2">
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between text-slate-400">
                <span className="font-semibold uppercase">Predicted Failure Probabilities</span>
                <span className="font-mono text-indigo-400">{modelUsed}</span>
              </div>
              {predictions.slice(0, 6).map((p) => (
                <div key={p.test_case_id} className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800">
                  <div className="flex justify-between font-semibold">
                    <span>
                      <span className="font-mono text-indigo-500 mr-1.5">{p.code}</span>
                      {p.title}
                    </span>
                    <span className="text-rose-500">{Math.round(p.failure_probability * 100)}%</span>
                  </div>
                  <div className="text-slate-400 mt-1">{p.top_drivers.join(' · ')}</div>
                </div>
              ))}
            </div>

            <div className="space-y-4">
              {suitePlan && (
                <div className="p-3.5 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs space-y-1">
                  <div className="font-bold text-indigo-400">
                    Optimized CI Selection: {suitePlan.selected_count} selected / {suitePlan.deferred_count} deferred
                  </div>
                  <div>
                    Captures <strong>{suitePlan.risk_coverage_percentage}%</strong> of predicted failure risk in{' '}
                    <strong>{suitePlan.estimated_runtime_seconds}s</strong>.
                  </div>
                </div>
              )}
              {hotspots.length > 0 && (
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={hotspots}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Bar dataKey="hotspot_risk_index" fill="#f59e0b" radius={[4, 4, 0, 0]} name="Hotspot Risk" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
