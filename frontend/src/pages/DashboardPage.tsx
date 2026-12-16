import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area,
  Legend,
} from 'recharts'
import {
  FolderKanban,
  ClipboardCheck,
  PlayCircle,
  CheckCircle2,
  XCircle,
  SkipForward,
  Cpu,
  ShieldCheck,
  Bug,
  TrendingUp,
} from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project } from '../types'
import { Badge } from '../components/Badge'
import { LoadingState } from '../components/States'

interface DashboardData {
  kpis: {
    total_projects: number
    total_test_cases: number
    total_executions: number
    passed_tests: number
    failed_tests: number
    skipped_tests: number
    test_success_percentage: number
    automation_percentage: number
    test_coverage_percentage: number
    open_bugs: number
    total_bugs: number
  }
  recent_executions: {
    id: number
    name: string
    framework: string
    status: string
    total_tests: number
    passed_tests: number
    failed_tests: number
    duration_seconds: number
    created_at: string
  }[]
  execution_trend: { name: string; passed: number; failed: number; skipped: number; pass_rate: number }[]
  bug_severity_distribution: { name: string; value: number }[]
  coverage_trend: { label: string; line_coverage: number; branch_coverage: number }[]
}

const PIE_COLORS = ['#ef4444', '#f59e0b', '#6366f1', '#10b981', '#64748b']

export function DashboardPage() {
  const [projects, setProjects] = useState<Project[]>([])
  const [selectedProjectId, setSelectedProjectId] = useState<string>('')
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    apiRequest<Project[]>('/projects').then(setProjects).catch(() => {})
  }, [])

  useEffect(() => {
    setLoading(true)
    const q = selectedProjectId ? `?project_id=${selectedProjectId}` : ''
    apiRequest<DashboardData>(`/dashboard${q}`)
      .then(setData)
      .finally(() => setLoading(false))
  }, [selectedProjectId])

  if (loading || !data) return <LoadingState text="Loading enterprise quality metrics..." />

  const { kpis } = data
  const statCards = [
    { label: 'Total Projects', value: kpis.total_projects, icon: FolderKanban, color: 'text-indigo-500' },
    { label: 'Test Cases', value: kpis.total_test_cases, icon: ClipboardCheck, color: 'text-sky-500' },
    { label: 'Test Executions', value: kpis.total_executions, icon: PlayCircle, color: 'text-violet-500' },
    { label: 'Success Rate', value: `${kpis.test_success_percentage}%`, icon: TrendingUp, color: 'text-emerald-500' },
    { label: 'Passed Tests', value: kpis.passed_tests, icon: CheckCircle2, color: 'text-emerald-500' },
    { label: 'Failed Tests', value: kpis.failed_tests, icon: XCircle, color: 'text-rose-500' },
    { label: 'Skipped Tests', value: kpis.skipped_tests, icon: SkipForward, color: 'text-slate-400' },
    { label: 'Automation %', value: `${kpis.automation_percentage}%`, icon: Cpu, color: 'text-indigo-500' },
    { label: 'Code Coverage', value: `${kpis.test_coverage_percentage}%`, icon: ShieldCheck, color: 'text-teal-500' },
    { label: 'Open Bugs', value: kpis.open_bugs, icon: Bug, color: 'text-amber-500' },
  ]

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Enterprise Quality Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time test execution telemetry, automation ratio, coverage, and defect insights.
          </p>
        </div>
        <div className="w-full sm:w-64">
          <select
            className="input-field"
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
          >
            <option value="">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {statCards.map((c) => (
          <div key={c.label} className="card p-4 flex items-center justify-between">
            <div>
              <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{c.label}</div>
              <div className="text-2xl font-bold mt-1">{c.value}</div>
            </div>
            <div className={`p-2.5 rounded-xl bg-slate-100 dark:bg-slate-800 ${c.color}`}>
              <c.icon className="w-5 h-5" />
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold mb-4">Test Execution Trend (Passed vs Failed)</h3>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.execution_trend}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="passed" fill="#10b981" radius={[4, 4, 0, 0]} name="Passed" />
                <Bar dataKey="failed" fill="#ef4444" radius={[4, 4, 0, 0]} name="Failed" />
                <Bar dataKey="skipped" fill="#94a3b8" radius={[4, 4, 0, 0]} name="Skipped" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="text-sm font-semibold mb-4">Bugs by Severity</h3>
          <div className="h-72">
            {data.bug_severity_distribution.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.bug_severity_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={55}
                    outerRadius={85}
                    paddingAngle={4}
                    label
                  >
                    {data.bug_severity_distribution.map((_, idx) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                No bug data for selected scope.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Coverage Trend & Recent Executions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-5">
          <h3 className="text-sm font-semibold mb-4">Coverage Trend (%)</h3>
          <div className="h-64">
            {data.coverage_trend.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.coverage_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                  <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="line_coverage" stroke="#14b8a6" fill="#14b8a6" fillOpacity={0.2} name="Line %" />
                  <Area type="monotone" dataKey="branch_coverage" stroke="#6366f1" fill="#6366f1" fillOpacity={0.15} name="Branch %" />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                Run coverage.py analysis to view trend.
              </div>
            )}
          </div>
        </div>

        <div className="card p-5 lg:col-span-2 overflow-hidden">
          <h3 className="text-sm font-semibold mb-4">Recent Execution History</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs uppercase text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2.5 pr-4">Run Name</th>
                  <th className="py-2.5 pr-4">Framework</th>
                  <th className="py-2.5 pr-4">Status</th>
                  <th className="py-2.5 pr-4">Pass / Total</th>
                  <th className="py-2.5">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {data.recent_executions.map((run) => (
                  <tr key={run.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="py-2.5 pr-4 font-medium">{run.name}</td>
                    <td className="py-2.5 pr-4 uppercase text-xs text-slate-500">{run.framework}</td>
                    <td className="py-2.5 pr-4">
                      <Badge label={run.status} />
                    </td>
                    <td className="py-2.5 pr-4">
                      <span className="text-emerald-500 font-semibold">{run.passed_tests}</span> / {run.total_tests}
                    </td>
                    <td className="py-2.5 text-slate-500">{run.duration_seconds}s</td>
                  </tr>
                ))}
                {data.recent_executions.length === 0 && (
                  <tr>
                    <td colSpan={5} className="py-8 text-center text-slate-400">
                      No test runs recorded yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  )
}
