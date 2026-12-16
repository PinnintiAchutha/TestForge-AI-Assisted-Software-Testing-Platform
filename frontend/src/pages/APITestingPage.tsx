import React, { useEffect, useState } from 'react'
import { Globe, Play, Plus, CheckCircle2, XCircle, Gauge, GitCompare } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { APICollection, APIExecutionHistory, APIRequestItem, Project } from '../types'
import { useUI } from '../context/UIContext'
import { Modal } from '../components/Modal'

export function APITestingPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [collections, setCollections] = useState<APICollection[]>([])
  const [selectedCol, setSelectedCol] = useState<APICollection | null>(null)
  const [requests, setRequests] = useState<APIRequestItem[]>([])
  const [lastResult, setLastResult] = useState<APIExecutionHistory | null>(null)
  const [benchResult, setBenchResult] = useState<{
    total_requests: number
    success_rate_pct: number
    throughput_rps: number
    latency_ms: { min: number; avg: number; p50: number; p95: number; p99: number; max: number }
  } | null>(null)
  const [driftOpen, setDriftOpen] = useState(false)
  const [baselineJson, setBaselineJson] = useState('{"status":"ok","service":"TestForge","version":"1.0.0"}')
  const [candidateJson, setCandidateJson] = useState('{"status":"ok","service":"TestForge","env":"staging"}')
  const [driftResult, setDriftResult] = useState<{
    has_breaking_drift: boolean
    missing_fields: string[]
    new_fields: string[]
    type_mismatches: { field: string; expected_type: string; actual_type: string }[]
  } | null>(null)

  const [colModal, setColModal] = useState(false)
  const [reqModal, setReqModal] = useState(false)
  const [colForm, setColForm] = useState({ name: '', base_url: 'http://127.0.0.1:8000', description: '' })
  const [reqForm, setReqForm] = useState({
    name: '',
    method: 'GET',
    url: '/api/v1/health',
    expected_status: 200,
    max_response_time_ms: 1000,
    body_text: '',
    schema_text: '{"type":"object","required":["status"]}',
  })

  const loadCollections = (pid: string) => {
    apiRequest<APICollection[]>(`/api-testing/collections?project_id=${pid}`).then((cols) => {
      setCollections(cols)
      if (cols.length > 0) {
        selectCollection(cols[0])
      } else {
        setSelectedCol(null)
        setRequests([])
      }
    })
  }

  const selectCollection = (col: APICollection) => {
    setSelectedCol(col)
    apiRequest<APIRequestItem[]>(`/api-testing/requests?collection_id=${col.id}`).then(setRequests)
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        loadCollections(first)
      }
    })
  }, [])

  const createCollection = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiRequest('/api-testing/collections', {
        method: 'POST',
        body: JSON.stringify({ ...colForm, project_id: Number(projectId) }),
      })
      toast('API Collection created', 'success')
      setColModal(false)
      loadCollections(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed', 'error')
    }
  }

  const createRequest = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedCol) return
    try {
      const body_json = reqForm.body_text.trim() ? JSON.parse(reqForm.body_text) : null
      const response_schema = reqForm.schema_text.trim() ? JSON.parse(reqForm.schema_text) : null
      await apiRequest('/api-testing/requests', {
        method: 'POST',
        body: JSON.stringify({
          collection_id: selectedCol.id,
          name: reqForm.name,
          method: reqForm.method,
          url: reqForm.url,
          expected_status: Number(reqForm.expected_status),
          max_response_time_ms: Number(reqForm.max_response_time_ms),
          body_json,
          response_schema,
        }),
      })
      toast('API Request added', 'success')
      setReqModal(false)
      selectCollection(selectedCol)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Invalid JSON or request error', 'error')
    }
  }

  const runRequest = async (reqId: number) => {
    try {
      const res = await apiRequest<APIExecutionHistory>(`/api-testing/requests/${reqId}/execute`, {
        method: 'POST',
      })
      setLastResult(res)
      toast(res.passed ? `Passed (${res.status_code} in ${res.response_time_ms}ms)` : 'API Validation Failed', res.passed ? 'success' : 'error')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Execution failed', 'error')
    }
  }

  const runCollection = async () => {
    if (!selectedCol) return
    try {
      const summary = await apiRequest<{
        total_requests: number
        passed: number
        failed: number
        executions: APIExecutionHistory[]
      }>(`/api-testing/collections/${selectedCol.id}/execute`, { method: 'POST' })
      toast(`Collection finished: ${summary.passed}/${summary.total_requests} passed`, summary.failed > 0 ? 'error' : 'success')
      if (summary.executions.length > 0) setLastResult(summary.executions[0])
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Collection run failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">API Testing Studio</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Execute HTTPX requests with status assertions, response-time SLAs, and JSON Schema contract validation.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            className="input-field w-52"
            value={projectId}
            onChange={(e) => {
              setProjectId(e.target.value)
              loadCollections(e.target.value)
            }}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
          <button onClick={() => setColModal(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> New Collection
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-4 space-y-3">
          <h3 className="text-sm font-semibold">API Collections</h3>
          {collections.map((c) => (
            <button
              key={c.id}
              onClick={() => selectCollection(c)}
              className={`w-full text-left p-3 rounded-xl border text-xs ${
                selectedCol?.id === c.id
                  ? 'border-indigo-500 bg-indigo-500/10'
                  : 'border-slate-200 dark:border-slate-800'
              }`}
            >
              <div className="font-bold flex items-center gap-1.5">
                <Globe className="w-3.5 h-3.5 text-indigo-500" /> {c.name}
              </div>
              <div className="text-slate-400 mt-1 truncate">{c.base_url}</div>
            </button>
          ))}
        </div>

        <div className="card p-5 lg:col-span-2 space-y-4">
          {selectedCol ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <h3 className="font-bold">{selectedCol.name}</h3>
                  <div className="text-xs text-slate-400">{selectedCol.base_url}</div>
                </div>
                <div className="flex gap-2">
                  <button onClick={() => setDriftOpen(true)} className="btn-secondary">
                    <GitCompare className="w-4 h-4" /> Contract Drift
                  </button>
                  <button onClick={() => setReqModal(true)} className="btn-secondary">
                    <Plus className="w-4 h-4" /> Add Request
                  </button>
                  <button onClick={runCollection} className="btn-primary">
                    <Play className="w-4 h-4" /> Run All
                  </button>
                </div>
              </div>

              <div className="space-y-2">
                {requests.map((r) => (
                  <div
                    key={r.id}
                    className="p-3 rounded-xl border border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3 text-xs"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-bold px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-500">
                          {r.method}
                        </span>
                        <span className="font-semibold">{r.name}</span>
                      </div>
                      <div className="text-slate-400 font-mono mt-1 truncate">
                        {r.url} · Expect {r.expected_status} · SLA ≤ {r.max_response_time_ms}ms
                      </div>
                    </div>
                    <div className="flex gap-2 shrink-0">
                      <button
                        onClick={async () => {
                          try {
                            const b = await apiRequest<typeof benchResult>(
                              `/api-testing/requests/${r.id}/benchmark`,
                              {
                                method: 'POST',
                                body: JSON.stringify({ total_requests: 15, concurrency: 3 }),
                              }
                            )
                            setBenchResult(b)
                            toast(`Benchmark: ${b?.throughput_rps} RPS (p95 ${b?.latency_ms.p95}ms)`, 'success')
                          } catch (err: unknown) {
                            toast(err instanceof Error ? err.message : 'Benchmark failed', 'error')
                          }
                        }}
                        className="btn-secondary py-1.5 px-2.5 text-xs"
                        title="Run 15-request concurrent latency benchmark"
                      >
                        <Gauge className="w-3.5 h-3.5" /> Bench
                      </button>
                      <button onClick={() => runRequest(r.id)} className="btn-primary py-1.5 px-3 text-xs">
                        <Play className="w-3.5 h-3.5" /> Send
                      </button>
                    </div>
                  </div>
                ))}
              </div>

              {benchResult && (
                <div className="p-4 rounded-xl border border-indigo-500/30 bg-indigo-500/5 text-xs space-y-2">
                  <div className="font-bold text-indigo-400 flex items-center justify-between">
                    <span>Concurrent Benchmark ({benchResult.total_requests} requests)</span>
                    <span>{benchResult.throughput_rps} req/s · {benchResult.success_rate_pct}% OK</span>
                  </div>
                  <div className="grid grid-cols-6 gap-2 text-center">
                    {Object.entries(benchResult.latency_ms).map(([k, v]) => (
                      <div key={k} className="p-2 rounded bg-white/60 dark:bg-slate-900">
                        <div className="uppercase text-[10px] text-slate-400">{k}</div>
                        <div className="font-bold">{v}ms</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {lastResult && (
                <div className="mt-4 p-4 rounded-xl bg-slate-950 text-slate-100 space-y-3 text-xs">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2 font-semibold">
                      {lastResult.passed ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                      ) : (
                        <XCircle className="w-4 h-4 text-rose-400" />
                      )}
                      Status: {lastResult.status_code ?? 'ERR'} · {lastResult.response_time_ms}ms
                    </div>
                    <div className="flex gap-2">
                      <span className={lastResult.status_valid ? 'text-emerald-400' : 'text-rose-400'}>
                        Status {lastResult.status_valid ? '✓' : '✗'}
                      </span>
                      <span className={lastResult.schema_valid ? 'text-emerald-400' : 'text-rose-400'}>
                        Schema {lastResult.schema_valid ? '✓' : '✗'}
                      </span>
                      <span className={lastResult.response_time_valid ? 'text-emerald-400' : 'text-rose-400'}>
                        SLA {lastResult.response_time_valid ? '✓' : '✗'}
                      </span>
                    </div>
                  </div>
                  {lastResult.validation_errors.length > 0 && (
                    <div className="text-rose-400">{lastResult.validation_errors.join(' | ')}</div>
                  )}
                  <pre className="p-2.5 rounded bg-slate-900 overflow-x-auto max-h-44 font-mono">
                    {lastResult.response_body}
                  </pre>
                </div>
              )}
            </>
          ) : (
            <div className="py-16 text-center text-sm text-slate-400">Select or create an API collection.</div>
          )}
        </div>
      </div>

      <Modal open={driftOpen} title="API Contract Drift Detector" onClose={() => setDriftOpen(false)} maxWidth="max-w-2xl">
        <div className="space-y-3 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block font-medium mb-1">Baseline JSON</label>
              <textarea
                className="input-field font-mono"
                rows={5}
                value={baselineJson}
                onChange={(e) => setBaselineJson(e.target.value)}
              />
            </div>
            <div>
              <label className="block font-medium mb-1">Candidate JSON</label>
              <textarea
                className="input-field font-mono"
                rows={5}
                value={candidateJson}
                onChange={(e) => setCandidateJson(e.target.value)}
              />
            </div>
          </div>
          <button
            onClick={async () => {
              try {
                const res = await apiRequest<typeof driftResult>('/api-testing/contract-drift', {
                  method: 'POST',
                  body: JSON.stringify({
                    baseline: JSON.parse(baselineJson),
                    candidate: JSON.parse(candidateJson),
                  }),
                })
                setDriftResult(res)
              } catch {
                toast('Invalid JSON input', 'error')
              }
            }}
            className="btn-primary"
          >
            <GitCompare className="w-4 h-4" /> Compare Contracts
          </button>
          {driftResult && (
            <div className="p-3 rounded-lg bg-slate-950 text-slate-100 space-y-1">
              <div className={driftResult.has_breaking_drift ? 'text-rose-400 font-bold' : 'text-emerald-400 font-bold'}>
                {driftResult.has_breaking_drift ? 'Breaking Schema Drift Detected' : 'Backward Compatible'}
              </div>
              <div>Missing Fields: {driftResult.missing_fields.join(', ') || 'None'}</div>
              <div>New Fields: {driftResult.new_fields.join(', ') || 'None'}</div>
              <div>Type Mismatches: {driftResult.type_mismatches.map((m) => `${m.field} (${m.expected_type}→${m.actual_type})`).join(', ') || 'None'}</div>
            </div>
          )}
        </div>
      </Modal>

      <Modal open={colModal} title="New API Collection" onClose={() => setColModal(false)}>
        <form onSubmit={createCollection} className="space-y-4">
          <input
            className="input-field"
            placeholder="Collection Name"
            value={colForm.name}
            onChange={(e) => setColForm({ ...colForm, name: e.target.value })}
            required
          />
          <input
            className="input-field"
            placeholder="Base URL (e.g. http://127.0.0.1:8000)"
            value={colForm.base_url}
            onChange={(e) => setColForm({ ...colForm, base_url: e.target.value })}
          />
          <button type="submit" className="btn-primary w-full">
            Create Collection
          </button>
        </form>
      </Modal>

      <Modal open={reqModal} title="Add API Request" onClose={() => setReqModal(false)}>
        <form onSubmit={createRequest} className="space-y-3">
          <input
            className="input-field"
            placeholder="Request Name"
            value={reqForm.name}
            onChange={(e) => setReqForm({ ...reqForm, name: e.target.value })}
            required
          />
          <div className="grid grid-cols-3 gap-2">
            <select
              className="input-field"
              value={reqForm.method}
              onChange={(e) => setReqForm({ ...reqForm, method: e.target.value })}
            >
              <option>GET</option>
              <option>POST</option>
              <option>PUT</option>
              <option>PATCH</option>
              <option>DELETE</option>
            </select>
            <input
              className="input-field col-span-2"
              placeholder="/api/v1/health"
              value={reqForm.url}
              onChange={(e) => setReqForm({ ...reqForm, url: e.target.value })}
              required
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              className="input-field"
              placeholder="Expected Status"
              value={reqForm.expected_status}
              onChange={(e) => setReqForm({ ...reqForm, expected_status: Number(e.target.value) })}
            />
            <input
              type="number"
              className="input-field"
              placeholder="Max Time (ms)"
              value={reqForm.max_response_time_ms}
              onChange={(e) => setReqForm({ ...reqForm, max_response_time_ms: Number(e.target.value) })}
            />
          </div>
          <textarea
            className="input-field font-mono text-xs"
            rows={3}
            placeholder="Optional JSON Body"
            value={reqForm.body_text}
            onChange={(e) => setReqForm({ ...reqForm, body_text: e.target.value })}
          />
          <textarea
            className="input-field font-mono text-xs"
            rows={3}
            placeholder="Expected Response JSON Schema"
            value={reqForm.schema_text}
            onChange={(e) => setReqForm({ ...reqForm, schema_text: e.target.value })}
          />
          <button type="submit" className="btn-primary w-full">
            Save Request
          </button>
        </form>
      </Modal>
    </div>
  )
}
