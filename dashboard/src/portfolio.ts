import snapshotFile from './portfolio-snapshot.json'
import type { Case, Defect, Endpoint, Latest, Result, Run } from './api'

type RecordedRun = Run & { results: Result[] }
type Snapshot = {
  version: number; recorded_at: string; target: string; cases: Case[]; runs: RecordedRun[]; defects: Defect[]; endpoints: Endpoint[]
}
const snapshot = snapshotFile as Snapshot
const runs = snapshot.runs.map(({ results: _results, ...summary }) => summary)
const latest: Latest = {}
for (const run of snapshot.runs) for (const result of run.results) {
  latest[result.id] ??= { status: result.status, run_id: run.id }
}

function page<T>(items: T[], params: URLSearchParams) {
  const offset = Math.max(0, Number(params.get('offset')) || 0)
  return items.slice(offset, offset + (Number(params.get('limit')) || 30))
}

export function recordedResponse(path: string): unknown {
  const { pathname, searchParams } = new URL(path, 'http://portfolio.invalid')
  switch (pathname) {
    case '/recording': return { recorded_at: snapshot.recorded_at, target: snapshot.target }
    case '/runs': return page(runs, searchParams)
    case '/cases': return snapshot.cases
    case '/cases/latest': return latest
    case '/defects': return page(snapshot.defects, searchParams)
    case '/explorer/endpoints': return snapshot.endpoints
    case '/analytics/failures': {
      const failures = new Map<string, { case_id: string; run_id: string; name: string; module: string; count: number }>()
      for (const run of snapshot.runs.slice(0, Number(searchParams.get('limit')) || 20)) for (const result of run.results) {
        if (result.status !== 'failed' && result.status !== 'error') continue
        const item = failures.get(result.id) ?? { case_id: result.id, run_id: run.id, name: result.name, module: result.module, count: 0 }
        item.count += 1
        failures.set(result.id, item)
      }
      return [...failures.values()].sort((a, b) => b.count - a.count || a.case_id.localeCompare(b.case_id))
    }
  }
  const match = /^\/runs\/([\w-]+)(\/logs)?$/.exec(pathname)
  const run = match && snapshot.runs.find(candidate => candidate.id === match[1])
  if (!run) throw new Error('That record is unavailable in this portfolio snapshot.')
  if (match[2]) return { lines: [
    `${run.created_at} recorded execution ${run.id}`,
    ...run.results.flatMap(result => [
      `${result.name} · ${result.status} (${result.duration_ms} ms)`,
      ...result.http.map(exchange => `  ${exchange.method} ${exchange.path} → HTTP ${exchange.status} (${Math.round(exchange.elapsed_ms)} ms)`),
      ...result.issues.map(issue => `  ${issue.reason}`),
    ]),
  ] }
  return { ...run, reports: { json: `data:application/json;charset=utf-8,${encodeURIComponent(JSON.stringify(run, null, 2))}` } }
}
