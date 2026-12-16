import React, { useEffect, useState } from 'react'
import { Plus, Download, Upload, History, Layers, ClipboardCheck } from 'lucide-react'
import { apiRequest, downloadWithAuth } from '../api/client'
import type { Project, TestCase, TestSuite } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'
import { Modal } from '../components/Modal'
import { LoadingState, EmptyState } from '../components/States'

export function TestCasesPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState<string>('')
  const [cases, setCases] = useState<TestCase[]>([])
  const [suites, setSuites] = useState<TestSuite[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [priorityFilter, setPriorityFilter] = useState('')
  const [tab, setTab] = useState<'cases' | 'suites'>('cases')

  const [caseModal, setCaseModal] = useState(false)
  const [suiteModal, setSuiteModal] = useState(false)
  const [versionsModal, setVersionsModal] = useState<{ code: string; versions: { version_number: number; change_note?: string; created_at: string }[] } | null>(null)

  const [caseForm, setCaseForm] = useState({
    title: '',
    description: '',
    preconditions: '',
    expected_result: '',
    category: 'functional',
    test_type: 'positive',
    priority: 'high',
    severity: 'major',
    is_automated: false,
    stepAction: 'Execute target workflow with valid payload',
    stepExpected: 'Operation succeeds with expected output',
  })

  const [suiteForm, setSuiteForm] = useState({
    name: '',
    description: '',
    suite_type: 'regression',
    selectedIds: [] as number[],
  })

  const loadData = async (pid?: string) => {
    setLoading(true)
    const activePid = pid ?? projectId
    const q = activePid ? `?project_id=${activePid}` : ''
    try {
      const [c, s] = await Promise.all([
        apiRequest<TestCase[]>(`/test-cases${q}`),
        apiRequest<TestSuite[]>(`/test-suites${q}`),
      ])
      setCases(c)
      setSuites(s)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        loadData(first)
      } else {
        setLoading(false)
      }
    })
  }, [])

  const handleCreateCase = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    try {
      await apiRequest('/test-cases', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          title: caseForm.title,
          description: caseForm.description,
          preconditions: caseForm.preconditions,
          expected_result: caseForm.expected_result,
          category: caseForm.category,
          test_type: caseForm.test_type,
          priority: caseForm.priority,
          severity: caseForm.severity,
          is_automated: caseForm.is_automated,
          steps: [
            {
              step_number: 1,
              action: caseForm.stepAction,
              expected_result: caseForm.stepExpected,
            },
          ],
        }),
      })
      toast('Test case created', 'success')
      setCaseModal(false)
      loadData()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create test case', 'error')
    }
  }

  const handleCreateSuite = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    try {
      await apiRequest('/test-suites', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          name: suiteForm.name,
          description: suiteForm.description,
          suite_type: suiteForm.suite_type,
          test_case_ids: suiteForm.selectedIds,
        }),
      })
      toast('Test suite created', 'success')
      setSuiteModal(false)
      loadData()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create suite', 'error')
    }
  }

  const handleImport = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !projectId) return
    const fmt = file.name.endsWith('.csv') ? 'csv' : 'json'
    const fd = new FormData()
    fd.append('file', file)
    try {
      const imported = await apiRequest<TestCase[]>(`/test-cases/import/${projectId}?format=${fmt}`, {
        method: 'POST',
        body: fd,
      })
      toast(`Imported ${imported.length} test cases`, 'success')
      loadData()
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Import failed', 'error')
    }
  }

  const openVersions = async (tc: TestCase) => {
    const versions = await apiRequest<
      { version_number: number; change_note?: string; created_at: string }[]
    >(`/test-cases/${tc.id}/versions`)
    setVersionsModal({ code: tc.code, versions })
  }

  const filtered = cases.filter((c) => {
    const matchSearch =
      !search ||
      c.title.toLowerCase().includes(search.toLowerCase()) ||
      c.code.toLowerCase().includes(search.toLowerCase())
    const matchPrio = !priorityFilter || c.priority === priorityFilter
    return matchSearch && matchPrio
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Test Cases & Suites</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Author manual & automated test cases, track version history, and import/export CSV or JSON.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            className="input-field w-52"
            value={projectId}
            onChange={(e) => {
              setProjectId(e.target.value)
              loadData(e.target.value)
            }}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>

          {projectId && (
            <>
              <button
                onClick={() =>
                  downloadWithAuth(`/test-cases/export/${projectId}?format=csv`, `test_cases_${projectId}.csv`)
                }
                className="btn-secondary"
              >
                <Download className="w-4 h-4" /> CSV
              </button>
              <button
                onClick={() =>
                  downloadWithAuth(`/test-cases/export/${projectId}?format=json`, `test_cases_${projectId}.json`)
                }
                className="btn-secondary"
              >
                <Download className="w-4 h-4" /> JSON
              </button>
              <label className="btn-secondary cursor-pointer">
                <Upload className="w-4 h-4" /> Import
                <input type="file" accept=".csv,.json" className="hidden" onChange={handleImport} />
              </label>
            </>
          )}

          <button onClick={() => setSuiteModal(true)} className="btn-secondary">
            <Layers className="w-4 h-4" /> New Suite
          </button>
          <button onClick={() => setCaseModal(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> New Test Case
          </button>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex gap-2">
          <button
            onClick={() => setTab('cases')}
            className={`px-3.5 py-2 rounded-lg text-sm font-medium ${
              tab === 'cases' ? 'bg-indigo-600 text-white' : 'btn-secondary'
            }`}
          >
            Test Cases ({cases.length})
          </button>
          <button
            onClick={() => setTab('suites')}
            className={`px-3.5 py-2 rounded-lg text-sm font-medium ${
              tab === 'suites' ? 'bg-indigo-600 text-white' : 'btn-secondary'
            }`}
          >
            Test Suites ({suites.length})
          </button>
        </div>

        {tab === 'cases' && (
          <div className="flex gap-2">
            <input
              className="input-field w-56"
              placeholder="Filter by code or title..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select
              className="input-field w-36"
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
            >
              <option value="">All Priorities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
        )}
      </div>

      {loading ? (
        <LoadingState />
      ) : tab === 'cases' ? (
        filtered.length === 0 ? (
          <EmptyState
            icon={ClipboardCheck}
            title="No test cases found"
            description="Create manual test cases or generate them with the AI Test Generator."
          />
        ) : (
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase text-slate-500 bg-slate-50 dark:bg-slate-800/50 border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Code</th>
                    <th className="px-4 py-3">Title</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Priority</th>
                    <th className="px-4 py-3">Quality</th>
                    <th className="px-4 py-3">Mode</th>
                    <th className="px-4 py-3 text-right">Versions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filtered.map((tc) => (
                    <tr key={tc.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                      <td className="px-4 py-3 font-mono text-xs font-semibold text-indigo-500">{tc.code}</td>
                      <td className="px-4 py-3">
                        <div className="font-medium">{tc.title}</div>
                        <div className="text-xs text-slate-400">
                          {tc.category} {tc.ai_generated ? '· AI Generated' : ''}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <Badge label={tc.test_type} />
                      </td>
                      <td className="px-4 py-3">
                        <Badge label={tc.priority} />
                      </td>
                      <td className="px-4 py-3 font-semibold">{tc.quality_score}/100</td>
                      <td className="px-4 py-3 text-xs">{tc.is_automated ? 'Automated' : 'Manual'}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          onClick={() => openVersions(tc)}
                          className="inline-flex items-center gap-1 text-xs text-indigo-500 hover:underline"
                        >
                          <History className="w-3.5 h-3.5" /> v{tc.version}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {suites.map((s) => (
            <div key={s.id} className="card p-5">
              <div className="flex items-center justify-between mb-2">
                <h3 className="font-bold">{s.name}</h3>
                <Badge label={s.suite_type} />
              </div>
              <p className="text-xs text-slate-500 mb-3">{s.description || 'No description.'}</p>
              <div className="text-xs font-semibold text-indigo-500">{s.test_case_count} linked test cases</div>
            </div>
          ))}
        </div>
      )}

      {/* Create Case Modal */}
      <Modal open={caseModal} title="Create Test Case" onClose={() => setCaseModal(false)} maxWidth="max-w-2xl">
        <form onSubmit={handleCreateCase} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Title</label>
            <input
              className="input-field"
              value={caseForm.title}
              onChange={(e) => setCaseForm({ ...caseForm, title: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Category</label>
              <select
                className="input-field"
                value={caseForm.category}
                onChange={(e) => setCaseForm({ ...caseForm, category: e.target.value })}
              >
                <option value="functional">Functional</option>
                <option value="security">Security</option>
                <option value="api">API</option>
                <option value="data_validation">Validation</option>
                <option value="performance">Performance</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Type</label>
              <select
                className="input-field"
                value={caseForm.test_type}
                onChange={(e) => setCaseForm({ ...caseForm, test_type: e.target.value })}
              >
                <option value="positive">Positive</option>
                <option value="negative">Negative</option>
                <option value="boundary">Boundary</option>
                <option value="equivalence">Equivalence</option>
                <option value="edge_case">Edge Case</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Priority</label>
              <select
                className="input-field"
                value={caseForm.priority}
                onChange={(e) => setCaseForm({ ...caseForm, priority: e.target.value })}
              >
                <option value="critical">Critical</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Severity</label>
              <select
                className="input-field"
                value={caseForm.severity}
                onChange={(e) => setCaseForm({ ...caseForm, severity: e.target.value })}
              >
                <option value="blocker">Blocker</option>
                <option value="critical">Critical</option>
                <option value="major">Major</option>
                <option value="minor">Minor</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Expected Result</label>
            <input
              className="input-field"
              value={caseForm.expected_result}
              onChange={(e) => setCaseForm({ ...caseForm, expected_result: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Step 1 Action</label>
              <input
                className="input-field"
                value={caseForm.stepAction}
                onChange={(e) => setCaseForm({ ...caseForm, stepAction: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Step 1 Expected</label>
              <input
                className="input-field"
                value={caseForm.stepExpected}
                onChange={(e) => setCaseForm({ ...caseForm, stepExpected: e.target.value })}
                required
              />
            </div>
          </div>
          <label className="flex items-center gap-2 text-xs">
            <input
              type="checkbox"
              checked={caseForm.is_automated}
              onChange={(e) => setCaseForm({ ...caseForm, is_automated: e.target.checked })}
            />
            Automated test case
          </label>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setCaseModal(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Save Test Case
            </button>
          </div>
        </form>
      </Modal>

      {/* Suite Modal */}
      <Modal open={suiteModal} title="Create Test Suite" onClose={() => setSuiteModal(false)}>
        <form onSubmit={handleCreateSuite} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Suite Name</label>
            <input
              className="input-field"
              value={suiteForm.name}
              onChange={(e) => setSuiteForm({ ...suiteForm, name: e.target.value })}
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Suite Type</label>
            <select
              className="input-field"
              value={suiteForm.suite_type}
              onChange={(e) => setSuiteForm({ ...suiteForm, suite_type: e.target.value })}
            >
              <option value="smoke">Smoke</option>
              <option value="regression">Regression</option>
              <option value="integration">Integration</option>
              <option value="e2e">E2E</option>
              <option value="api">API</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Select Test Cases</label>
            <div className="max-h-44 overflow-y-auto border border-slate-200 dark:border-slate-700 rounded-lg p-2 space-y-1 text-xs">
              {cases.map((c) => (
                <label key={c.id} className="flex items-center gap-2 p-1 hover:bg-slate-50 dark:hover:bg-slate-800 rounded">
                  <input
                    type="checkbox"
                    checked={suiteForm.selectedIds.includes(c.id)}
                    onChange={(e) => {
                      setSuiteForm((prev) => ({
                        ...prev,
                        selectedIds: e.target.checked
                          ? [...prev.selectedIds, c.id]
                          : prev.selectedIds.filter((id) => id !== c.id),
                      }))
                    }}
                  />
                  <span className="font-mono text-indigo-500">{c.code}</span>
                  <span className="truncate">{c.title}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSuiteModal(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Create Suite
            </button>
          </div>
        </form>
      </Modal>

      {/* Versions Modal */}
      <Modal
        open={!!versionsModal}
        title={versionsModal ? `Version History — ${versionsModal.code}` : ''}
        onClose={() => setVersionsModal(null)}
      >
        <div className="space-y-3">
          {versionsModal?.versions.map((v) => (
            <div key={v.version_number} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
              <div className="font-bold">Version {v.version_number}</div>
              <div className="text-slate-500 mt-0.5">{v.change_note}</div>
              <div className="text-slate-400 mt-1">{new Date(v.created_at).toLocaleString()}</div>
            </div>
          ))}
        </div>
      </Modal>
    </div>
  )
}
