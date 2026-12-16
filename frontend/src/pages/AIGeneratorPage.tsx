import React, { useEffect, useState } from 'react'
import { Sparkles, CheckCircle2, AlertTriangle, Plus, Cpu } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project, Requirement } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface GeneratedCase {
  title: string
  description: string
  preconditions: string
  expected_result: string
  category: string
  test_type: string
  priority: string
  severity: string
  quality_score: number
  is_duplicate_risk: boolean
  potential_duplicates: { existing_code: string; existing_title: string; similarity: number }[]
  steps: { step_number: number; action: string; test_data?: string; expected_result: string }[]
}

interface GenerationResponse {
  analysis: {
    primary_category: string
    extracted_keywords: string[]
    requirement_complexity: string
    detected_constraints: Record<string, unknown>[]
  }
  generated_test_cases: GeneratedCase[]
  coverage_suggestions: string[]
  saved_test_cases: { id: number; code: string; title: string }[]
}

export function AIGeneratorPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState<string>('')
  const [requirements, setRequirements] = useState<Requirement[]>([])
  const [selectedReqId, setSelectedReqId] = useState<string>('')
  const [reqTitle, setReqTitle] = useState('')
  const [reqText, setReqText] = useState(
    'Users must authenticate with valid JWT tokens and password length between 8 and 64 characters. Admin endpoints must reject unauthorized roles with HTTP 403.'
  )
  const [moduleName, setModuleName] = useState('AuthGateway')
  const [saveToProject, setSaveToProject] = useState(true)
  const [includeTypes, setIncludeTypes] = useState<string[]>([
    'positive',
    'negative',
    'boundary',
    'equivalence',
    'edge_case',
  ])
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<GenerationResponse | null>(null)

  const loadReqs = (pid: string) => {
    if (!pid) return
    apiRequest<Requirement[]>(`/requirements?project_id=${pid}`).then(setRequirements).catch(() => {})
  }

  useEffect(() => {
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) {
        const first = String(p[0].id)
        setProjectId(first)
        loadReqs(first)
      }
    })
  }, [])

  const toggleType = (t: string) => {
    setIncludeTypes((prev) => (prev.includes(t) ? prev.filter((x) => x !== t) : [...prev, t]))
  }

  const handleSaveRequirement = async () => {
    if (!projectId || !reqTitle.trim() || !reqText.trim()) return
    try {
      const created = await apiRequest<Requirement>('/requirements', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          title: reqTitle,
          description: reqText,
          module_name: moduleName,
        }),
      })
      toast('Requirement saved & indexed', 'success')
      setReqTitle('')
      setSelectedReqId(String(created.id))
      loadReqs(projectId)
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Failed to save requirement', 'error')
    }
  }

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusy(true)
    try {
      const res = await apiRequest<GenerationResponse>('/ai/generate-tests', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          requirement_id: selectedReqId ? Number(selectedReqId) : null,
          requirement_text: reqText,
          module_name: moduleName,
          include_types: includeTypes,
          save_to_project: saveToProject,
        }),
      })
      setResult(res)
      toast(
        `Generated ${res.generated_test_cases.length} test cases${
          saveToProject ? ` (${res.saved_test_cases.length} saved)` : ''
        }`,
        'success'
      )
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'AI generation failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <Sparkles className="w-6 h-6 text-indigo-500" />
            AI-Assisted Test Case Generator
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            100% local TF-IDF, NLP, Boundary Value, Equivalence Partitioning, and Duplicate Detection engine.
          </p>
        </div>
        <select
          className="input-field sm:w-64"
          value={projectId}
          onChange={(e) => {
            setProjectId(e.target.value)
            loadReqs(e.target.value)
          }}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.key} — {p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <form onSubmit={handleGenerate} className="card p-5 space-y-4 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-sm">Requirement Specification Input</h3>
            <span className="text-xs px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-500 font-medium">
              Zero External API Keys Required
            </span>
          </div>

          {requirements.length > 0 && (
            <div>
              <label className="block text-xs font-medium mb-1">Load Existing Project Requirement (Optional)</label>
              <select
                className="input-field"
                value={selectedReqId}
                onChange={(e) => {
                  const id = e.target.value
                  setSelectedReqId(id)
                  const found = requirements.find((r) => String(r.id) === id)
                  if (found) {
                    setReqText(found.description)
                    setModuleName(found.module_name || 'Core')
                  }
                }}
              >
                <option value="">-- Custom requirement text --</option>
                {requirements.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title} ({r.category})
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium mb-1">Module Name</label>
              <input
                className="input-field"
                value={moduleName}
                onChange={(e) => setModuleName(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">New Requirement Title (to save)</label>
              <div className="flex gap-2">
                <input
                  className="input-field"
                  placeholder="Optional title to save..."
                  value={reqTitle}
                  onChange={(e) => setReqTitle(e.target.value)}
                />
                <button
                  type="button"
                  onClick={handleSaveRequirement}
                  disabled={!reqTitle.trim()}
                  className="btn-secondary shrink-0"
                >
                  <Plus className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Requirement Text</label>
            <textarea
              className="input-field"
              rows={5}
              value={reqText}
              onChange={(e) => setReqText(e.target.value)}
              required
            />
          </div>

          <div>
            <label className="block text-xs font-medium mb-2">Test Design Techniques</label>
            <div className="flex flex-wrap gap-2">
              {['positive', 'negative', 'boundary', 'equivalence', 'edge_case'].map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => toggleType(t)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium border capitalize ${
                    includeTypes.includes(t)
                      ? 'bg-indigo-600 text-white border-indigo-600'
                      : 'border-slate-300 dark:border-slate-700 text-slate-500'
                  }`}
                >
                  {t.replace('_', ' ')}
                </button>
              ))}
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <label className="flex items-center gap-2 text-xs font-medium">
              <input
                type="checkbox"
                checked={saveToProject}
                onChange={(e) => setSaveToProject(e.target.checked)}
              />
              Automatically save non-duplicate test cases to project
            </label>
            <button type="submit" disabled={busy} className="btn-primary">
              <Cpu className="w-4 h-4" />
              {busy ? 'Analyzing NLP & Generating...' : 'Analyze & Generate Tests'}
            </button>
          </div>
        </form>

        <div className="card p-5 space-y-4">
          <h3 className="font-semibold text-sm">NLP Analysis & Coverage Insights</h3>
          {result ? (
            <div className="space-y-4 text-xs">
              <div>
                <div className="text-slate-400 mb-1">Detected Category & Complexity</div>
                <div className="flex gap-2">
                  <Badge label={result.analysis.primary_category} />
                  <Badge label={result.analysis.requirement_complexity} />
                </div>
              </div>
              <div>
                <div className="text-slate-400 mb-1.5">TF-IDF Extracted Keywords</div>
                <div className="flex flex-wrap gap-1.5">
                  {result.analysis.extracted_keywords.map((kw) => (
                    <span
                      key={kw}
                      className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-500 font-mono"
                    >
                      {kw}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <div className="text-slate-400 mb-1.5">AI Coverage Suggestions</div>
                <ul className="space-y-1.5">
                  {result.coverage_suggestions.map((s, idx) => (
                    <li key={idx} className="flex items-start gap-1.5 text-slate-600 dark:text-slate-300">
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500 shrink-0 mt-0.5" />
                      <span>{s}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ) : (
            <div className="text-xs text-slate-400 py-10 text-center">
              Run AI analysis to inspect TF-IDF keywords, numeric constraints, and coverage gaps.
            </div>
          )}
        </div>
      </div>

      {result && (
        <div className="space-y-4">
          <h3 className="text-base font-bold">
            Generated Test Cases ({result.generated_test_cases.length})
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {result.generated_test_cases.map((tc, idx) => (
              <div key={idx} className="card p-4 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="font-semibold text-sm">{tc.title}</h4>
                  <span className="text-xs font-bold px-2 py-0.5 rounded bg-emerald-500/10 text-emerald-500 shrink-0">
                    Quality {tc.quality_score}
                  </span>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Badge label={tc.test_type} />
                  <Badge label={tc.priority} />
                  <Badge label={tc.category} />
                  {tc.is_duplicate_risk && (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-amber-500/15 text-amber-500">
                      <AlertTriangle className="w-3 h-3" /> Potential Duplicate
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-500 dark:text-slate-400">{tc.description}</p>
                <div className="text-xs space-y-1 bg-slate-50 dark:bg-slate-800/50 p-2.5 rounded-lg">
                  {tc.steps.map((s) => (
                    <div key={s.step_number}>
                      <span className="font-semibold">Step {s.step_number}:</span> {s.action} →{' '}
                      <span className="text-emerald-500">{s.expected_result}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
