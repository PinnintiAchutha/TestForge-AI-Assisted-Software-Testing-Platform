import React, { useEffect, useState } from 'react'
import { Table2, Sparkles, Play, Download, Upload, Plus, Trash2 } from 'lucide-react'
import { apiRequest, downloadWithAuth } from '../api/client'
import type { Project, TestScript } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface FieldSpec {
  name: string
  field_type: string
  required: boolean
  min_value?: number
  max_value?: number
}

interface DatasetItem {
  id: number
  name: string
  source_format: string
  row_count: number
  rows: Record<string, unknown>[]
  validation_summary: { valid_rows?: number; invalid_rows?: number; is_fully_valid?: boolean }
}

interface ParamRunItem {
  id: number
  name: string
  total_rows: number
  passed_rows: number
  failed_rows: number
  duration_seconds: number
  row_results: {
    row_index: number
    row_label: string
    case_type: string
    status: string
    duration_ms: number
    error?: string
  }[]
}

export function DataDrivenPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [datasets, setDatasets] = useState<DatasetItem[]>([])
  const [scripts, setScripts] = useState<TestScript[]>([])
  const [paramRuns, setParamRuns] = useState<ParamRunItem[]>([])
  const [selectedDs, setSelectedDs] = useState<DatasetItem | null>(null)
  const [selectedRun, setSelectedRun] = useState<ParamRunItem | null>(null)

  const [dsName, setDsName] = useState('Transfer Boundary Matrix')
  const [nominalCount, setNominalCount] = useState(4)
  const [includeBoundary, setIncludeBoundary] = useState(true)
  const [includeInvalid, setIncludeInvalid] = useState(true)
  const [fields, setFields] = useState<FieldSpec[]>([
    { name: 'amount', field_type: 'integer', required: true, min_value: 1, max_value: 50000 },
    { name: 'user_email', field_type: 'email', required: true },
  ])
  const [runScriptId, setRunScriptId] = useState('')
  const [busy, setBusy] = useState(false)

  const loadAll = (pid: string) => {
    if (!pid) return
    apiRequest<DatasetItem[]>(`/data-driven/datasets?project_id=${pid}`).then((d) => {
      setDatasets(d)
      if (d.length > 0 && !selectedDs) setSelectedDs(d[0])
    })
    apiRequest<TestScript[]>(`/execution/scripts?project_id=${pid}`).then((s) => {
      setScripts(s)
      if (s.length > 0 && !runScriptId) setRunScriptId(String(s[0].id))
    })
    apiRequest<ParamRunItem[]>(`/data-driven/parameterized-runs?project_id=${pid}`).then((r) => {
      setParamRuns(r)
      if (r.length > 0 && !selectedRun) setSelectedRun(r[0])
    })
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

  const generateSynthetic = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusy(true)
    try {
      const res = await apiRequest<{ dataset_id: number; row_count: number }>('/data-driven/datasets/generate-synthetic', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          name: dsName,
          fields,
          nominal_count: nominalCount,
          include_boundary: includeBoundary,
          include_invalid_edge: includeInvalid,
          save_dataset: true,
        }),
      })
      toast(`Generated ${res.row_count} synthetic test rows`, 'success')
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Generation failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const executeParameterized = async () => {
    if (!projectId || !selectedDs || !runScriptId) return
    setBusy(true)
    try {
      const res = await apiRequest<ParamRunItem>('/data-driven/parameterized-runs/execute', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          dataset_id: selectedDs.id,
          test_script_id: Number(runScriptId),
          name: `${selectedDs.name} Matrix`,
          max_rows: 15,
        }),
      })
      setSelectedRun(res)
      toast(`Parameterized run: ${res.passed_rows}/${res.total_rows} rows passed`, res.failed_rows > 0 ? 'error' : 'success')
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Parameterized run failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file || !projectId) return
    const ext = file.name.split('.').pop()?.toLowerCase() || 'csv'
    const fd = new FormData()
    fd.append('file', file)
    try {
      await apiRequest(`/data-driven/datasets/import/${projectId}?name=${encodeURIComponent(file.name)}&format=${ext}`, {
        method: 'POST',
        body: fd,
      })
      toast(`Imported ${file.name}`, 'success')
      loadAll(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Import failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Table2 className="w-6 h-6 text-indigo-500" />
            Data-Driven Matrix & Synthetic Data Generator
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Generate nominal, boundary-value, and edge-case datasets, import/export CSV/JSON/Excel, and run parameterized tests.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            className="input-field w-56"
            value={projectId}
            onChange={(e) => {
              setProjectId(e.target.value)
              setSelectedDs(null)
              loadAll(e.target.value)
            }}
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.key} — {p.name}
              </option>
            ))}
          </select>
          <label className="btn-secondary cursor-pointer">
            <Upload className="w-4 h-4" /> Import CSV/JSON/XLSX
            <input type="file" accept=".csv,.json,.xlsx" className="hidden" onChange={handleUpload} />
          </label>
        </div>
      </div>

      {/* Synthetic Generator */}
      <form onSubmit={generateSynthetic} className="card p-5 space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex-1 min-w-[200px]">
            <label className="block text-xs font-medium mb-1">Dataset Name</label>
            <input className="input-field" value={dsName} onChange={(e) => setDsName(e.target.value)} required />
          </div>
          <div className="w-28">
            <label className="block text-xs font-medium mb-1">Nominal Rows</label>
            <input
              type="number"
              min={1}
              max={100}
              className="input-field"
              value={nominalCount}
              onChange={(e) => setNominalCount(Number(e.target.value))}
            />
          </div>
          <label className="flex items-center gap-1.5 text-xs pb-2">
            <input type="checkbox" checked={includeBoundary} onChange={(e) => setIncludeBoundary(e.target.checked)} />
            Boundary Values
          </label>
          <label className="flex items-center gap-1.5 text-xs pb-2">
            <input type="checkbox" checked={includeInvalid} onChange={(e) => setIncludeInvalid(e.target.checked)} />
            Invalid & Edge Probes
          </label>
          <button type="submit" disabled={busy} className="btn-primary">
            <Sparkles className="w-4 h-4" /> Generate Dataset
          </button>
        </div>

        <div className="space-y-2">
          <div className="flex items-center justify-between text-xs font-semibold uppercase text-slate-400">
            <span>Schema Fields</span>
            <button
              type="button"
              onClick={() => setFields((prev) => [...prev, { name: `field_${prev.length + 1}`, field_type: 'string', required: true }])}
              className="btn-secondary py-1 px-2 text-xs"
            >
              <Plus className="w-3 h-3" /> Add Field
            </button>
          </div>
          {fields.map((f, idx) => (
            <div key={idx} className="grid grid-cols-12 gap-2 items-center text-xs">
              <input
                className="input-field col-span-4 py-1.5"
                value={f.name}
                onChange={(e) => setFields((p) => p.map((x, i) => (i === idx ? { ...x, name: e.target.value } : x)))}
              />
              <select
                className="input-field col-span-3 py-1.5"
                value={f.field_type}
                onChange={(e) => setFields((p) => p.map((x, i) => (i === idx ? { ...x, field_type: e.target.value } : x)))}
              >
                <option value="string">string</option>
                <option value="integer">integer</option>
                <option value="float">float</option>
                <option value="email">email</option>
                <option value="boolean">boolean</option>
                <option value="uuid">uuid</option>
                <option value="date">date</option>
                <option value="password">password</option>
              </select>
              <input
                type="number"
                className="input-field col-span-2 py-1.5"
                placeholder="Min"
                value={f.min_value ?? ''}
                onChange={(e) => setFields((p) => p.map((x, i) => (i === idx ? { ...x, min_value: e.target.value ? Number(e.target.value) : undefined } : x)))}
              />
              <input
                type="number"
                className="input-field col-span-2 py-1.5"
                placeholder="Max"
                value={f.max_value ?? ''}
                onChange={(e) => setFields((p) => p.map((x, i) => (i === idx ? { ...x, max_value: e.target.value ? Number(e.target.value) : undefined } : x)))}
              />
              <button
                type="button"
                onClick={() => setFields((p) => p.filter((_, i) => i !== idx))}
                className="col-span-1 text-slate-400 hover:text-rose-500"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>
      </form>

      {/* Datasets & Parameterized Runner */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card p-4 space-y-2.5">
          <h3 className="text-sm font-semibold">Saved Datasets ({datasets.length})</h3>
          {datasets.map((d) => (
            <button
              key={d.id}
              onClick={() => setSelectedDs(d)}
              className={`w-full text-left p-3 rounded-xl border text-xs ${
                selectedDs?.id === d.id ? 'border-indigo-500 bg-indigo-500/10' : 'border-slate-200 dark:border-slate-800'
              }`}
            >
              <div className="flex justify-between font-semibold">
                <span>{d.name}</span>
                <Badge label={d.source_format} />
              </div>
              <div className="text-slate-400 mt-1">
                {d.row_count} rows · {d.validation_summary?.valid_rows ?? d.row_count} valid
              </div>
            </button>
          ))}
        </div>

        <div className="card p-5 lg:col-span-2 space-y-4">
          {selectedDs ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-200 dark:border-slate-800">
                <div>
                  <h3 className="font-bold">{selectedDs.name}</h3>
                  <div className="text-xs text-slate-400">{selectedDs.row_count} rows ready</div>
                </div>
                <div className="flex flex-wrap gap-2">
                  {(['csv', 'json', 'xlsx'] as const).map((fmt) => (
                    <button
                      key={fmt}
                      onClick={() => downloadWithAuth(`/data-driven/datasets/${selectedDs.id}/export?format=${fmt}`, `dataset_${selectedDs.id}.${fmt}`)}
                      className="btn-secondary py-1.5 px-2.5 text-xs uppercase"
                    >
                      <Download className="w-3.5 h-3.5" /> {fmt}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap gap-2 items-center">
                <select className="input-field flex-1 min-w-[200px]" value={runScriptId} onChange={(e) => setRunScriptId(e.target.value)}>
                  {scripts.map((s) => (
                    <option key={s.id} value={s.id}>
                      Script: {s.name} ({s.framework})
                    </option>
                  ))}
                </select>
                <button onClick={executeParameterized} disabled={busy || !runScriptId} className="btn-primary">
                  <Play className="w-4 h-4" /> Run Parameterized Matrix
                </button>
              </div>

              <div className="overflow-x-auto max-h-52">
                <table className="w-full text-xs text-left">
                  <thead className="uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <tr>
                      <th className="py-2 pr-3">Label</th>
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2">Payload Preview</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {selectedDs.rows.slice(0, 12).map((r, i) => (
                      <tr key={i}>
                        <td className="py-1.5 pr-3 font-mono">{String(r._row_label || `row_${i + 1}`)}</td>
                        <td className="py-1.5 pr-3">
                          <Badge label={String(r._case_type || 'data')} />
                        </td>
                        <td className="py-1.5 font-mono text-slate-400 truncate max-w-md">{JSON.stringify(r)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {selectedRun && (
                <div className="p-3.5 rounded-xl bg-slate-950 text-slate-100 text-xs space-y-2">
                  <div className="font-bold flex justify-between">
                    <span>{selectedRun.name}</span>
                    <span>
                      {selectedRun.passed_rows}/{selectedRun.total_rows} rows passed ({selectedRun.duration_seconds}s)
                    </span>
                  </div>
                  <div className="max-h-36 overflow-y-auto space-y-1">
                    {selectedRun.row_results.map((rr) => (
                      <div key={rr.row_index} className="flex justify-between font-mono">
                        <span>
                          [{rr.case_type}] {rr.row_label}
                        </span>
                        <span className={rr.status === 'passed' ? 'text-emerald-400' : 'text-rose-400'}>
                          {rr.status} ({rr.duration_ms}ms)
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="py-16 text-center text-sm text-slate-400">
              Generate or import a dataset to inspect rows and execute parameterized runs.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
