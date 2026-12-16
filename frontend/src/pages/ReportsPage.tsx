import React, { useEffect, useState } from 'react'
import { FileBarChart2, Download, Plus } from 'lucide-react'
import { apiRequest, downloadWithAuth } from '../api/client'
import type { Project, ReportItem } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

export function ReportsPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [reports, setReports] = useState<ReportItem[]>([])
  const [title, setTitle] = useState('Executive Quality Scorecard')
  const [projectId, setProjectId] = useState('')
  const [reportType, setReportType] = useState('quality_scorecard')
  const [reportFormat, setReportFormat] = useState('pdf')
  const [busy, setBusy] = useState(false)

  const loadReports = () => {
    apiRequest<ReportItem[]>('/reports').then(setReports).catch(() => {})
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then(setProjects).catch(() => {})
    loadReports()
  }, [])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    setBusy(true)
    try {
      const rep = await apiRequest<ReportItem>('/reports/generate', {
        method: 'POST',
        body: JSON.stringify({
          project_id: projectId ? Number(projectId) : null,
          title,
          report_type: reportType,
          report_format: reportFormat,
        }),
      })
      toast(`Generated ${rep.report_format.toUpperCase()} report`, 'success')
      loadReports()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Report generation failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Reports & Quality Analytics</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Generate downloadable PDF, Excel (.xlsx), CSV, and JSON quality scorecards and periodic summaries.
        </p>
      </div>

      <form onSubmit={handleGenerate} className="card p-5 grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <div className="md:col-span-2">
          <label className="block text-xs font-medium mb-1">Report Title</label>
          <input className="input-field" value={title} onChange={(e) => setTitle(e.target.value)} required />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Scope</label>
          <select className="input-field" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
            <option value="">All Projects</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="block text-xs font-medium mb-1">Type</label>
            <select className="input-field" value={reportType} onChange={(e) => setReportType(e.target.value)}>
              <option value="quality_scorecard">Scorecard</option>
              <option value="project">Project</option>
              <option value="execution">Execution</option>
              <option value="bug_analytics">Bugs</option>
              <option value="coverage">Coverage</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Format</label>
            <select className="input-field" value={reportFormat} onChange={(e) => setReportFormat(e.target.value)}>
              <option value="pdf">PDF</option>
              <option value="xlsx">Excel (.xlsx)</option>
              <option value="csv">CSV</option>
              <option value="json">JSON</option>
            </select>
          </div>
        </div>
        <button type="submit" disabled={busy} className="btn-primary">
          <Plus className="w-4 h-4" />
          {busy ? 'Generating...' : 'Generate Report'}
        </button>
      </form>

      <div className="card overflow-hidden">
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-slate-500 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800">
            <tr>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Format</th>
              <th className="px-4 py-3">Quality Score</th>
              <th className="px-4 py-3">Generated</th>
              <th className="px-4 py-3 text-right">Download</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {reports.map((r) => {
              const scorecard = (r.summary_data as { quality_scorecard?: { overall_quality_score?: number; grade?: string } })?.quality_scorecard
              return (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium flex items-center gap-2">
                    <FileBarChart2 className="w-4 h-4 text-indigo-500" /> {r.title}
                  </td>
                  <td className="px-4 py-3">
                    <Badge label={r.report_type} />
                  </td>
                  <td className="px-4 py-3 uppercase text-xs font-mono font-bold">{r.report_format}</td>
                  <td className="px-4 py-3 font-semibold">
                    {scorecard ? `${scorecard.overall_quality_score} (Grade ${scorecard.grade})` : '—'}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-400">
                    {new Date(r.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() =>
                        downloadWithAuth(`/reports/${r.id}/download`, `testforge_report_${r.id}.${r.report_format}`)
                      }
                      className="btn-secondary py-1 px-3 text-xs"
                    >
                      <Download className="w-3.5 h-3.5" /> Download
                    </button>
                  </td>
                </tr>
              )
            })}
            {reports.length === 0 && (
              <tr>
                <td colSpan={6} className="py-10 text-center text-slate-400">
                  No reports generated yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
