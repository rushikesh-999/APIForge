import { useEffect, useState } from 'react'

export const portfolioMode = import.meta.env.MODE === 'portfolio'
export type Recording = { recorded_at: string; target: string }

export type RunStatus = 'queued' | 'running' | 'completed' | 'failed'
export type CaseStatus = 'passed' | 'failed' | 'skipped' | 'error'
export type Case = {
  id: string; name: string; module: string; categories: string[]; requires_credentials: boolean
  expected_behavior?: string | null; priority?: 'High' | 'Medium'
}
export type Suite = { id: string; name: string; case_ids: string[]; total: number }
export type Exchange = { method: string; path: string; status: number; elapsed_ms: number }
export type Result = Case & {
  status: CaseStatus; started_at: string; duration_ms: number; expected: string | null; actual: string | null
  error_category: string | null; http: Exchange[]; issues: { phase: string; category: string; reason: string }[]
}
export type Run = {
  id: string; kind: 'suite' | 'case'; selection_id: string; environment: 'local'; status: RunStatus
  created_at: string; started_at: string | null; finished_at: string | null; duration_ms: number | null
  selected: number; executed: number; passed: number; failed: number; skipped: number; errors: number
  pass_rate: number | null; pytest_exit_code: number | null; error_category: string | null; error_message: string | null
}
export type RunDetail = Run & { results: Result[]; reports: Record<string, string> }
export type TargetHealth = {
  target: string; environment: string; healthy: boolean
  checks: { url: string; status_code: number | null; healthy: boolean; reason: string | null }[]
}
export type Latest = Record<string, { status: CaseStatus; run_id: string }>
export type Endpoint = { id: string; name: string; path: string; port: number; method: 'GET' | 'POST'; authentication: 'none' | 'sandbox'; params: string[]; example: string }
export type ExplorerResult = { status: number; elapsed_ms: number; size_bytes: number; headers: Record<string, string>; body: unknown; note: string | null }
export type Settings = {
  target: string; environment: string; mode: string; request_timeout_seconds: number; response_budget_ms: number
  run_timeout_seconds: number; run_rate_limit: number; run_rate_window_seconds: number
}
export type DefectStatus = 'New' | 'Open' | 'Confirmed' | 'Resolved' | 'Retest' | 'Closed'
export type Defect = {
  id: string; title: string; module: string; severity: 'Critical' | 'High' | 'Medium' | 'Low'
  priority: 'High' | 'Medium' | 'Low'; environment: 'local'; steps: string; expected: string; actual: string
  evidence: string; status: DefectStatus; created_at: string; updated_at: string; run_id: string | null; case_id: string | null
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  if (portfolioMode) {
    if (options.method && options.method !== 'GET') throw new Error('The recorded portfolio is read-only.')
    const { recordedResponse } = await import('./portfolio')
    return recordedResponse(path) as T
  }
  const response = await fetch(`/api${path}`, options)
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    throw new Error(typeof data?.detail === 'string' ? data.detail : `The local API returned HTTP ${response.status}.`)
  }
  return response.json()
}

export function send<T>(path: string, body: unknown, method: 'POST' | 'PATCH' = 'POST') {
  return api<T>(path, { method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
}

export function useResource<T>(path: string | null, interval = 0) {
  const polling = portfolioMode ? 0 : interval
  const [version, setVersion] = useState(0)
  const [state, setState] = useState<{ path: string; data?: T; error?: string }>({ path: '' })
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    let timer: number | undefined
    async function load() {
      try {
        const data = await api<T>(path!, { signal: controller.signal })
        if (!controller.signal.aborted) setState({ path: path!, data })
      } catch (error) {
        if (!controller.signal.aborted) {
          setState(previous => ({ path: path!, data: previous.path === path ? previous.data : undefined, error: errorMessage(error) }))
        }
      } finally {
        if (polling && !controller.signal.aborted) timer = window.setTimeout(load, polling)
      }
    }
    void load()
    return () => { controller.abort(); window.clearTimeout(timer) }
  }, [path, polling, version])
  const current = state.path === path ? state : undefined
  return { data: current?.data, error: current?.error, loading: Boolean(path && !current), reload: () => setVersion(value => value + 1) }
}

export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'The request could not be completed.'
}

export const active = (run?: Run | null) => run?.status === 'queued' || run?.status === 'running'
export const timestamp = (value: string | null, seconds = false) => value ? new Date(value).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', second: seconds ? '2-digit' : undefined }) : '—'
export const duration = (ms: number | null) => ms == null ? '—' : ms >= 1000 ? `${(ms / 1000).toFixed(2)} s` : `${Math.round(ms)} ms`
export const percent = (value: number | null) => value == null ? '—' : `${value.toFixed(1).replace(/\.0$/, '')}%`
export const label = (name: string) => name.replace(/^module:/, '').replace(/[_-]/g, ' ').replace(/\b\w/g, char => char.toUpperCase())
export const runLabel = (run: Run) => run.kind === 'suite' ? label(run.selection_id) : run.selection_id.split('::').at(-1)?.replace(/^test_/, '').replaceAll('_', ' ') ?? 'Individual case'

export function endpointTimes(results: Result[]) {
  const groups = new Map<string, number[]>()
  for (const result of results) for (const exchange of result.http) {
    const key = `${exchange.method} ${exchange.path.replace(/\/\d+(?=\/|$)/g, '/{id}')}`
    const values = groups.get(key) ?? []
    values.push(exchange.elapsed_ms)
    groups.set(key, values)
  }
  return [...groups].map(([endpoint, values]) => ({ endpoint, count: values.length, average: values.reduce((sum, value) => sum + value, 0) / values.length, maximum: Math.max(...values) })).sort((a, b) => b.average - a.average)
}
