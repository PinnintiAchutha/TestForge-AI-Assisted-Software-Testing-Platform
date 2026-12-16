import React, { useEffect, useState } from 'react'
import { Play, ShieldCheck, Plus, Clock, Terminal, Bug } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project, TestRun, TestScript } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'
import { Modal } from '../components/Modal'

export function ExecutionPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [scripts, setScripts] = useState<TestScript[]>([])
  const [runs, setRuns] = useState<TestRun[]>([])
  const [selectedRun, setSelectedRun] = useState<TestRun | null>(null)
  const [scriptModal, setScriptModal] = useState(false)
  const [busy, setBusy] = useState(false)

  const [runName, setRunName] = useState('Local Pytest Verification Run')
  const [framework, setFramework] = useState('pytest')
  const [targetPath, setTargetPath] = useState('')
  const [parallelWorkers, setParallelWorkers] = useState(2)
  const [timeoutSec, setTimeoutSec] = useState(60)
  const [runInBg, setRunInBg] = useState(false)

  const [scriptForm, setScriptForm] = useState({
    name: 'test_custom_validation',
    framework: 'pytest',
    timeout_seconds: 30,
    script_content:
      'def test_addition():\n    assert 2 + 2 == 4\n\ndef test_string_ops():\n    assert "testforge".upper() == "TESTFORGE"\n',
  })

  const loadAll = (pid: string) => {
    if (!pid) return
    apiRequest<TestScript[]>(`/execution/scripts?project_id=${pid}`).then(setScripts).catch(() => {})
    apiRequest<TestRun[]>(`/execution/runs?project_id=${pid}`)
      .then((r) => {
        setRuns(r)
        if (r.length > 0 && !selectedRun) setSelectedRun(r[0])
      })
      .catch(() => {})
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

  const handleCreateScript = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const created = await apiRequest<TestScript>('/execution/scripts', {
        method: 'POST',
        body: JSON.stringify({ ...scriptForm, project_id: Number(projectId) }),
      })
      toast(
        created.is_validated
          ? 'Script saved & passed AST security validation'
          : `Script saved with security warning: ${created.validation_notes}`,
        created.is_validated ? 'success' : 'error'
      )
      setScriptModal(false)
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create script', 'error')
    }
  }

  const handleRunTests = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusy(true)
    try {
      const run = await apiRequest<TestRun>('/execution/runs', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          name: runName,
          framework,
          target_path: targetPath.trim() || null,
          parallel_workers: parallelWorkers,
          timeout_seconds: timeoutSec,
          run_in_background: runInBg,
        }),
      })
      toast(`Test run '${run.name}' ${run.status}`, run.failed_tests > 0 ? 'error' : 'success')
      setSelectedRun(run)
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Execution failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const fileBugFromFailure = async (resultId: number) => {
    try {
      const bug = await apiRequest<{ bug_key: string }>(`/bugs/from-result/${resultId}`, {
        method: 'POST',
      })
      toast(`Bug ${bug.bug_key} created with AI root-cause hints`, 'success')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to create bug', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Automated Testing Engine</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            AST-validated isolated execution for Pytest, Selenium, Playwright, and HTTPX scripts.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            className="input-field w-56"
            value={projectId}
            onChange={(e) => {
              setProjectId(e.target.value)
              setSelectedRun(null)
              loadAll(e.target.value)
            }}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
          <button onClick={() => setScriptModal(true)} className="btn-secondary">
            <Plus className="w-4 h-4" /> Add Script
          </button>
        </div>
      </div>

      {/* Launch Run Panel */}
      <form onSubmit={handleRunTests} className="card p-5 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
        <div className="md:col-span-2">
          <label className="block text-xs font-medium mb-1">Run Name</label>
          <input className="input-field" value={runName} onChange={(e) => setRunName(e.target.value)} required />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Framework</label>
          <select className="input-field" value={framework} onChange={(e) => setFramework(e.target.value)}>
            <option value="pytest">Pytest</option>
            <option value="selenium">Selenium</option>
            <option value="playwright">Playwright</option>
            <option value="httpx">HTTPX</option>
          </select>
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Local Target Path (Optional)</label>
          <input
            className="input-field"
            placeholder="e.g. sample_projects/calculator_service"
            value={targetPath}
            onChange={(e) => setTargetPath(e.target.value)}
          />
        </div>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label className="block text-xs font-medium mb-1">Workers</label>
            <input
              type="number"
              min={1}
              max={8}
              className="input-field"
              value={parallelWorkers}
              onChange={(e) => setParallelWorkers(Number(e.target.value))}
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Timeout (s)</label>
            <input
              type="number"
              min={5}
              max={600}
              className="input-field"
              value={timeoutSec}
              onChange={(e) => setTimeoutSec(Number(e.target.value))}
            />
          </div>
        </div>
        <div className="flex flex-col gap-1.5">
          <label className="flex items-center gap-1.5 text-xs">
            <input type="checkbox" checked={runInBg} onChange={(e) => setRunInBg(e.target.checked)} />
            Background job
          </label>
          <button type="submit" disabled={busy} className="btn-primary w-full">
            <Play className="w-4 h-4" />
            {busy ? 'Running...' : 'Execute Tests'}
          </button>
        </div>
      </form>

      {/* Scripts & Runs Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="space-y-4">
          <div className="card p-4">
            <h3 className="text-sm font-semibold mb-3">Validated Test Scripts ({scripts.length})</h3>
            <div className="space-y-2.5 max-h-64 overflow-y-auto">
              {scripts.map((s) => (
                <div key={s.id} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
                  <div className="flex items-center justify-between font-semibold">
                    <span>{s.name}</span>
                    <span className="uppercase text-[10px] px-1.5 py-0.5 rounded bg-indigo-500/10 text-indigo-500">
                      {s.framework}
                    </span>
                  </div>
                  <div className="flex items-center gap-1 text-emerald-500 mt-1">
                    <ShieldCheck className="w-3.5 h-3.5" />
                    <span>{s.is_validated ? 'AST Safe' : 'Blocked'}</span>
                    <span className="text-slate-400 ml-auto flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {s.timeout_seconds}s
                    </span>
                  </div>
                </div>
              ))}
              {scripts.length === 0 && <div className="text-xs text-slate-400">No scripts saved yet.</div>}
            </div>
          </div>

          <div className="card p-4">
            <h3 className="text-sm font-semibold mb-3">Execution History</h3>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {runs.map((r) => (
                <button
                  key={r.id}
                  onClick={() => setSelectedRun(r)}
                  className={`w-full text-left p-3 rounded-lg border text-xs transition-colors ${
                    selectedRun?.id === r.id
                      ? 'border-indigo-500 bg-indigo-500/10'
                      : 'border-slate-200 dark:border-slate-800 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                  }`}
                >
                  <div className="flex items-center justify-between font-semibold">
                    <span className="truncate">{r.name}</span>
                    <Badge label={r.status} />
                  </div>
                  <div className="text-slate-400 mt-1 flex justify-between">
                    <span>
                      {r.passed_tests} pass / {r.failed_tests} fail
                    </span>
                    <span>{r.duration_seconds}s</span>
                  </div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Selected Run Inspector */}
        <div className="card p-5 lg:col-span-2 space-y-4">
          {selectedRun ? (
            <>
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <div>
                  <h3 className="font-bold text-base">{selectedRun.name}</h3>
                  <div className="text-xs text-slate-400">
                    Run #{selectedRun.id} · {selectedRun.framework.toUpperCase()} · {selectedRun.duration_seconds}s
                  </div>
                </div>
                <Badge label={selectedRun.status} />
              </div>

              <div className="space-y-2">
                <h4 className="text-xs font-semibold uppercase text-slate-400">
                  Test Case Results ({selectedRun.results?.length || 0})
                </h4>
                <div className="divide-y divide-slate-100 dark:divide-slate-800 max-h-64 overflow-y-auto">
                  {selectedRun.results?.map((res) => (
                    <div key={res.id} className="py-2.5 flex items-start justify-between gap-3 text-xs">
                      <div className="min-w-0 flex-1">
                        <div className="font-mono font-semibold truncate">{res.test_name}</div>
                        {res.error_message && (
                          <div className="text-rose-500 mt-1 break-words">{res.error_message}</div>
                        )}
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span className="text-slate-400">{res.duration_ms}ms</span>
                        <Badge label={res.status} />
                        {res.status !== 'passed' && res.status !== 'skipped' && (
                          <button
                            onClick={() => fileBugFromFailure(res.id)}
                            className="px-2 py-1 rounded bg-rose-500/10 text-rose-500 hover:bg-rose-500/20 flex items-center gap-1"
                            title="Create bug from failure"
                          >
                            <Bug className="w-3 h-3" /> Log Bug
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="text-xs font-semibold uppercase text-slate-400 mb-2 flex items-center gap-1.5">
                  <Terminal className="w-3.5 h-3.5" /> Execution Console Log
                </h4>
                <pre className="p-3 rounded-xl bg-slate-950 text-slate-200 text-xs font-mono overflow-x-auto max-h-60">
                  {selectedRun.execution_log || 'No console output recorded.'}
                </pre>
              </div>
            </>
          ) : (
            <div className="py-20 text-center text-sm text-slate-400">
              Select a test run or execute a new run to view logs and granular results.
            </div>
          )}
        </div>
      </div>

      {/* Add Script Modal */}
      <Modal open={scriptModal} title="Add Automated Test Script" onClose={() => setScriptModal(false)} maxWidth="max-w-2xl">
        <form onSubmit={handleCreateScript} className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <label className="block text-xs font-medium mb-1">Script Name</label>
              <input
                className="input-field"
                value={scriptForm.name}
                onChange={(e) => setScriptForm({ ...scriptForm, name: e.target.value })}
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Framework</label>
              <select
                className="input-field"
                value={scriptForm.framework}
                onChange={(e) => setScriptForm({ ...scriptForm, framework: e.target.value })}
              >
                <option value="pytest">Pytest</option>
                <option value="selenium">Selenium</option>
                <option value="playwright">Playwright</option>
                <option value="httpx">HTTPX</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Python Test Script (AST Validated)</label>
            <textarea
              className="input-field font-mono text-xs"
              rows={9}
              value={scriptForm.script_content}
              onChange={(e) => setScriptForm({ ...scriptForm, script_content: e.target.value })}
              required
            />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setScriptModal(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" className="btn-primary">
              Validate & Save Script
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
