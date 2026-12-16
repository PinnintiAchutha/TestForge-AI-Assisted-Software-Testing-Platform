import React, { useEffect, useState } from 'react'
import { MonitorPlay, Code2, Play, Plus, Trash2, CheckCircle2, XCircle } from 'lucide-react'
import { apiRequest } from '../api/client'
import type { Project } from '../types'
import { useUI } from '../context/UIContext'
import { Badge } from '../components/Badge'

interface Capabilities {
  selenium_installed: boolean
  playwright_installed: boolean
  pillow_installed: boolean
  recommended_mode: string
  notes: Record<string, string>
}

interface StepItem {
  step_number: number
  action: string
  selector: string
  value: string
}

interface FlowExecResult {
  test_run_id: number
  status: string
  framework: string
  passed_steps: number
  failed_steps: number
  page_title: string
  dom_element_count: number
  compiled_script: string
  execution_log: string
  step_results: {
    step_number: number
    action: string
    status: string
    duration_ms: number
    error_message?: string
  }[]
}

export function BrowserAutomationPage() {
  const { toast } = useUI()
  const [projects, setProjects] = useState<Project[]>([])
  const [projectId, setProjectId] = useState('')
  const [caps, setCaps] = useState<Capabilities | null>(null)
  const [tab, setTab] = useState<'flow' | 'pom'>('flow')

  // Flow builder state
  const [flowName, setFlowName] = useState('Login Page DOM Smoke')
  const [framework, setFramework] = useState<'playwright' | 'selenium'>('playwright')
  const [targetUrl, setTargetUrl] = useState('http://127.0.0.1:5173')
  const [customHtml, setCustomHtml] = useState(
    '<html><head><title>TestForge Portal</title></head><body><h1>TestForge Enterprise</h1><form><input id="email" name="email"/><button data-testid="submit-btn">Sign In</button></form></body></html>'
  )
  const [steps, setSteps] = useState<StepItem[]>([
    { step_number: 1, action: 'goto', selector: '', value: '' },
    { step_number: 2, action: 'assert_title', selector: '', value: 'TestForge' },
    { step_number: 3, action: 'assert_element_exists', selector: '#email', value: '' },
    { step_number: 4, action: 'assert_element_exists', selector: "[data-testid='submit-btn']", value: '' },
    { step_number: 5, action: 'assert_text', selector: 'body', value: 'TestForge Enterprise' },
  ])
  const [execResult, setExecResult] = useState<FlowExecResult | null>(null)
  const [busy, setBusy] = useState(false)

  // POM generator state
  const [pageName, setPageName] = useState('Login')
  const [pomCode, setPomCode] = useState('')

  useEffect(() => {
    apiRequest<Capabilities>('/browser/capabilities').then(setCaps).catch(() => {})
    apiRequest<Project[]>('/projects').then((p) => {
      setProjects(p)
      if (p.length > 0) setProjectId(String(p[0].id))
    })
  }, [])

  const addStep = () => {
    setSteps((prev) => [
      ...prev,
      { step_number: prev.length + 1, action: 'assert_element_exists', selector: 'body', value: '' },
    ])
  }

  const removeStep = (idx: number) => {
    setSteps((prev) =>
      prev.filter((_, i) => i !== idx).map((s, i) => ({ ...s, step_number: i + 1 }))
    )
  }

  const runFlow = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!projectId) return
    setBusy(true)
    try {
      const res = await apiRequest<FlowExecResult>('/browser/execute-flow', {
        method: 'POST',
        body: JSON.stringify({
          project_id: Number(projectId),
          flow_name: flowName,
          framework,
          target_url: targetUrl,
          custom_html: customHtml.trim() || null,
          steps,
          save_as_script: true,
        }),
      })
      setExecResult(res)
      toast(
        `Browser flow ${res.status}: ${res.passed_steps}/${res.passed_steps + res.failed_steps} steps passed`,
        res.failed_steps > 0 ? 'error' : 'success'
      )
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'Browser flow failed', 'error')
    } finally {
      setBusy(false)
    }
  }

  const generatePom = async () => {
    try {
      const res = await apiRequest<{ code: string }>('/browser/generate-pom', {
        method: 'POST',
        body: JSON.stringify({
          page_name: pageName,
          framework,
          base_url: targetUrl,
          elements: [
            { name: 'email_input', selector_type: 'id', selector: 'email', element_type: 'input' },
            { name: 'submit_button', selector_type: 'testid', selector: 'submit-btn', element_type: 'button' },
            { name: 'heading_text', selector_type: 'css', selector: 'h1', element_type: 'text' },
          ],
        }),
      })
      setPomCode(res.code)
      toast(`Generated ${framework} Page Object Model`, 'success')
    } catch (err: unknown) {
      toast(err instanceof Error ? err.message : 'POM generation failed', 'error')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight flex items-center gap-2">
            <MonitorPlay className="w-6 h-6 text-indigo-500" />
            Selenium & Playwright Automation Studio
          </h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Visual browser flow builder, AST-validated script compiler, Page Object Model generator, and DOM verifier.
          </p>
        </div>
        <select className="input-field sm:w-60" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.key} — {p.name}
            </option>
          ))}
        </select>
      </div>

      {caps && (
        <div className="card p-4 flex flex-wrap items-center gap-4 text-xs">
          <div className="flex items-center gap-1.5">
            <span className={`w-2 h-2 rounded-full ${caps.playwright_installed ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            Playwright: {caps.playwright_installed ? 'Installed' : 'DOM/Compiler Mode'}
          </div>
          <div className="flex items-center gap-1.5">
            <span className={`w-2 h-2 rounded-full ${caps.selenium_installed ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            Selenium: {caps.selenium_installed ? 'Installed' : 'DOM/Compiler Mode'}
          </div>
          <div className="text-slate-400 ml-auto">Recommended Mode: {caps.recommended_mode}</div>
        </div>
      )}

      <div className="flex gap-2">
        <button
          onClick={() => setTab('flow')}
          className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
            tab === 'flow' ? 'bg-indigo-600 text-white' : 'btn-secondary'
          }`}
        >
          <Play className="w-4 h-4" /> Browser Flow Runner
        </button>
        <button
          onClick={() => setTab('pom')}
          className={`px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 ${
            tab === 'pom' ? 'bg-indigo-600 text-white' : 'btn-secondary'
          }`}
        >
          <Code2 className="w-4 h-4" /> Page Object Model Generator
        </button>
      </div>

      {tab === 'flow' ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form onSubmit={runFlow} className="card p-5 space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium mb-1">Flow Name</label>
                <input className="input-field" value={flowName} onChange={(e) => setFlowName(e.target.value)} required />
              </div>
              <div>
                <label className="block text-xs font-medium mb-1">Target Framework</label>
                <select
                  className="input-field"
                  value={framework}
                  onChange={(e) => setFramework(e.target.value as 'playwright' | 'selenium')}
                >
                  <option value="playwright">Playwright</option>
                  <option value="selenium">Selenium</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">Target URL</label>
              <input className="input-field" value={targetUrl} onChange={(e) => setTargetUrl(e.target.value)} required />
            </div>

            <div>
              <label className="block text-xs font-medium mb-1">
                Inline HTML Fixture (leave empty to fetch live Target URL)
              </label>
              <textarea
                className="input-field font-mono text-xs"
                rows={3}
                value={customHtml}
                onChange={(e) => setCustomHtml(e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold uppercase text-slate-400">Browser Steps</label>
                <button type="button" onClick={addStep} className="btn-secondary py-1 px-2.5 text-xs">
                  <Plus className="w-3.5 h-3.5" /> Add Step
                </button>
              </div>
              {steps.map((st, i) => (
                <div key={i} className="grid grid-cols-12 gap-2 items-center text-xs">
                  <span className="col-span-1 font-mono text-slate-400">#{st.step_number}</span>
                  <select
                    className="input-field col-span-4 py-1.5"
                    value={st.action}
                    onChange={(e) =>
                      setSteps((prev) =>
                        prev.map((x, idx) => (idx === i ? { ...x, action: e.target.value } : x))
                      )
                    }
                  >
                    <option value="goto">goto</option>
                    <option value="click">click</option>
                    <option value="fill">fill</option>
                    <option value="wait_for">wait_for</option>
                    <option value="assert_title">assert_title</option>
                    <option value="assert_element_exists">assert_element_exists</option>
                    <option value="assert_text">assert_text</option>
                    <option value="screenshot">screenshot</option>
                  </select>
                  <input
                    className="input-field col-span-3 py-1.5"
                    placeholder="Selector"
                    value={st.selector}
                    onChange={(e) =>
                      setSteps((prev) =>
                        prev.map((x, idx) => (idx === i ? { ...x, selector: e.target.value } : x))
                      )
                    }
                  />
                  <input
                    className="input-field col-span-3 py-1.5"
                    placeholder="Value"
                    value={st.value}
                    onChange={(e) =>
                      setSteps((prev) =>
                        prev.map((x, idx) => (idx === i ? { ...x, value: e.target.value } : x))
                      )
                    }
                  />
                  <button
                    type="button"
                    onClick={() => removeStep(i)}
                    className="col-span-1 text-slate-400 hover:text-rose-500"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              ))}
            </div>

            <button type="submit" disabled={busy} className="btn-primary w-full">
              <Play className="w-4 h-4" />
              {busy ? 'Executing Browser Flow...' : 'Compile & Execute Flow'}
            </button>
          </form>

          <div className="card p-5 space-y-4">
            <h3 className="font-semibold text-sm">Execution & Compiled Python Script</h3>
            {execResult ? (
              <div className="space-y-4 text-xs">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-bold">Run #{execResult.test_run_id}</span> · Title:{' '}
                    <span className="text-indigo-400">{execResult.page_title || 'N/A'}</span> ({execResult.dom_element_count} DOM nodes)
                  </div>
                  <Badge label={execResult.status} />
                </div>

                <div className="space-y-1.5">
                  {execResult.step_results.map((sr) => (
                    <div key={sr.step_number} className="flex items-center justify-between p-2 rounded bg-slate-50 dark:bg-slate-800/50">
                      <div className="flex items-center gap-2">
                        {sr.status === 'passed' ? (
                          <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                        ) : (
                          <XCircle className="w-4 h-4 text-rose-500" />
                        )}
                        <span className="font-mono">
                          Step {sr.step_number}: {sr.action}
                        </span>
                        {sr.error_message && <span className="text-rose-400">({sr.error_message})</span>}
                      </div>
                      <span className="text-slate-400">{sr.duration_ms}ms</span>
                    </div>
                  ))}
                </div>

                <div>
                  <div className="font-semibold text-slate-400 mb-1">Compiled {execResult.framework} Script</div>
                  <pre className="p-3 rounded-xl bg-slate-950 text-slate-200 font-mono overflow-x-auto max-h-60">
                    {execResult.compiled_script}
                  </pre>
                </div>
              </div>
            ) : (
              <div className="py-20 text-center text-sm text-slate-400">
                Execute a browser flow to inspect step verdicts and generated Playwright/Selenium code.
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="card p-5 space-y-4">
          <div className="flex flex-wrap gap-3 items-end">
            <div>
              <label className="block text-xs font-medium mb-1">Page Name</label>
              <input className="input-field w-48" value={pageName} onChange={(e) => setPageName(e.target.value)} />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Framework</label>
              <select
                className="input-field w-40"
                value={framework}
                onChange={(e) => setFramework(e.target.value as 'playwright' | 'selenium')}
              >
                <option value="playwright">Playwright</option>
                <option value="selenium">Selenium</option>
              </select>
            </div>
            <button onClick={generatePom} className="btn-primary">
              <Code2 className="w-4 h-4" /> Generate Page Object Class
            </button>
          </div>
          {pomCode && (
            <pre className="p-4 rounded-xl bg-slate-950 text-slate-200 text-xs font-mono overflow-x-auto">
              {pomCode}
            </pre>
          )}
        </div>
      )}
    </div>
  )
}
