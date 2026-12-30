import { useState } from 'react'
import { ArrowDownToLine, ArrowLeft, ArrowRight, Bug, ChevronDown, ClipboardList, Clock3, ListFilter, Play, Search, Terminal } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { active, duration, errorMessage, label, portfolioMode, runLabel, send, timestamp, useResource, type Case, type Latest, type Result, type Run, type RunDetail, type Suite } from '../api'
import { Badge, Empty, Loading, Notice, PageHeading, Panel, RunsTable } from '../components'

export function Cases() {
  const selection = useResource<Case[]>('/cases')
  const latest = useResource<Latest>('/cases/latest', 5000)
  const [query, setQuery] = useState('')
  const [module, setModule] = useState('')
  const [category, setCategory] = useState('')
  const [sort, setSort] = useState('name')
  const data = selection.data ?? []
  const modules = [...new Set(data.map(item => item.module))].sort()
  const categories = [...new Set(data.flatMap(item => item.categories))].sort()
  const visible = data.filter(item =>
    (!module || item.module === module) && (!category || item.categories.includes(category)) &&
    `${item.name} ${item.id} ${item.expected_behavior ?? ''}`.toLowerCase().includes(query.trim().toLowerCase()),
  ).sort((a, b) => {
    if (sort === 'module') return a.module.localeCompare(b.module) || a.name.localeCompare(b.name)
    if (sort === 'priority') return (a.priority ?? '').localeCompare(b.priority ?? '') || a.name.localeCompare(b.name)
    if (sort === 'result') return (latest.data?.[a.id]?.status ?? 'zz').localeCompare(latest.data?.[b.id]?.status ?? 'zz') || a.name.localeCompare(b.name)
    return a.name.localeCompare(b.name)
  })

  return <><PageHeading title="Test Cases" description="Browse the cases collected from the approved Pytest modules." />
    {selection.error && <Notice error>{selection.error}</Notice>}{latest.error && <Notice error>Latest results are unavailable. {latest.error}</Notice>}
    <Panel title="Automated catalogue" description={`${visible.length} of ${data.length} cases`}>
      <div className="filter-bar"><label className="search"><Search size={16} /><input aria-label="Search cases" value={query} onChange={event => setQuery(event.target.value)} placeholder="Search cases…" /></label>
        <select aria-label="Filter by module" value={module} onChange={event => setModule(event.target.value)}><option value="">All modules</option>{modules.map(name => <option key={name} value={name}>{label(name)}</option>)}</select>
        <select aria-label="Filter by category" value={category} onChange={event => setCategory(event.target.value)}><option value="">All categories</option>{categories.map(name => <option key={name} value={name}>{label(name)}</option>)}</select>
        <select aria-label="Sort cases" value={sort} onChange={event => setSort(event.target.value)}><option value="name">Sort by name</option><option value="module">Sort by module</option><option value="priority">Sort by priority</option><option value="result">Sort by result</option></select></div>
      {selection.loading ? <Loading /> : !visible.length ? <Empty title="No matching cases" body="Try another search or clear a filter." /> : <div className="table-scroll"><table><thead><tr><th>Case</th><th>Module</th><th>Categories</th><th>Priority</th><th>Automation</th><th>Latest result</th><th /></tr></thead><tbody>
        {visible.map(item => <tr key={item.id}><td className="case-cell"><details><summary className="row-title"><ChevronDown size={13} />{item.name}</summary><p>{item.expected_behavior ?? 'See the test source for expected behavior.'}</p><code>{item.id}</code></details></td><td>{label(item.module)}</td><td><div className="tag-row">{item.categories.filter(name => name !== 'regression').map(name => <span key={name} className="tag">{label(name)}</span>)}</div></td><td>{item.priority ?? '—'}</td><td><span className="tag">Pytest</span></td><td>{latest.data?.[item.id] ? <Link to={`/history?run=${latest.data[item.id].run_id}`}><Badge status={latest.data[item.id].status} /></Link> : <Badge status="unrun" text={portfolioMode ? 'No recorded result' : 'Not run'} />}</td><td>{!portfolioMode && <Link to={`/runner?case=${encodeURIComponent(item.id)}`} className="icon-button small" aria-label={`Run ${item.name}`}><Play size={14} /></Link>}</td></tr>)}
      </tbody></table></div>}
    </Panel></>
}

function TestResult({ result, runId }: { result: Result; runId: string }) {
  return <details className="result-row"><summary><span><ChevronDown size={15} /><span>{result.name}<small>{label(result.module)}</small></span></span><span><span className="mono muted">{duration(result.duration_ms)}</span><Badge status={result.status} /></span></summary>
    <div className="result-body"><code className="break-all muted">{result.id}</code>{result.issues.length > 0 && <><div className="comparison"><div><span>Expected</span><strong>{result.expected ?? 'Case assertion succeeds'}</strong></div><div><span>Actual</span><strong>{result.actual ?? label(result.error_category ?? result.status)}</strong></div></div>
      {result.issues.map((issue, index) => <p className="issue" key={index}>{issue.reason}</p>)}{!portfolioMode && <Link to={`/defects?run=${runId}&case=${encodeURIComponent(result.id)}`} className="button secondary small"><Bug size={14} /> Record defect</Link>}</>}
      {result.http.length > 0 && <div className="table-scroll exchange-table"><table><thead><tr><th>Method</th><th>Endpoint</th><th>HTTP status</th><th>Time</th></tr></thead><tbody>{result.http.map((item, index) => <tr key={index}><td>{item.method}</td><td><code>{item.path}</code></td><td className={item.status >= 400 ? 'ink-red' : 'ink-green'}>{item.status}</td><td>{duration(item.elapsed_ms)}</td></tr>)}</tbody></table></div>}</div>
  </details>
}

function RunInspector({ run, error, loading }: { run?: RunDetail; error?: string; loading: boolean }) {
  const [showLogs, setShowLogs] = useState(false)
  const logs = useResource<{ lines: string[] }>(showLogs && run ? `/runs/${run.id}/logs` : null, active(run) ? 2500 : 0)
  if (error && !run) return <Notice error>{error}</Notice>
  if (loading && !run) return <Panel><Loading text="Loading execution…" /></Panel>
  if (!run) return <Panel><Empty title="No execution selected" body="Results, timings, and request logs will appear here." /></Panel>

  return <Panel title="Execution details" description={`${runLabel(run)} · ${timestamp(run.created_at)}`} action={<Badge status={run.status} />}>
    <div className="inspector"><div className="run-meta"><code>{run.id}</code><span><Clock3 size={14} /> {duration(run.duration_ms)}</span>{run.pytest_exit_code != null && <span>Pytest exit {run.pytest_exit_code}</span>}</div>
      {error && <Notice error>{error}</Notice>}{run.error_message && <Notice error>{run.error_message}</Notice>}
      {active(run) && <Loading text={run.status === 'queued' ? 'Queued for the local worker…' : `Pytest is running ${run.selected} ${run.selected === 1 ? 'case' : 'cases'}…`} />}
      {run.finished_at && <div className="run-counts"><span><strong>{run.passed}</strong> passed</span><span><strong>{run.failed}</strong> failed</span><span><strong>{run.skipped}</strong> skipped</span><span><strong>{run.errors}</strong> errors</span></div>}
      {run.results.length > 0 && <div className="results">{[...run.results].sort((a, b) => Number(a.status === 'passed') - Number(b.status === 'passed')).map(result => <TestResult key={result.id} result={result} runId={run.id} />)}</div>}
      <div className="inspector-actions"><button className="button secondary small" onClick={() => setShowLogs(value => !value)} aria-expanded={showLogs}><Terminal size={15} /> {showLogs ? 'Hide logs' : 'View logs'}</button>{run.reports.html && <a className="button secondary small" href={run.reports.html}><ArrowDownToLine size={15} /> HTML report</a>}</div>
      {showLogs && (logs.error ? <Notice error>{logs.error}</Notice> : logs.loading ? <Loading text="Loading logs…" /> : <pre className="code-block log-output">{logs.data?.lines.join('\n')}</pre>)}
    </div>
  </Panel>
}

export function Runner() {
  return portfolioMode ? <>
    <PageHeading title="Test Runner" description="This portfolio displays results captured from real local Pytest executions." />
    <Panel><Empty title="Execution is read-only" body="Open an execution to inspect the recorded case results and HTTP evidence." action={<Link className="button primary" to="/history">View recorded runs <ArrowRight size={15} /></Link>} /></Panel>
  </> : <LiveRunner />
}

function LiveRunner() {
  const [parameters] = useSearchParams()
  const initial = parameters.get('case') ?? ''
  const [kind, setKind] = useState<'suite' | 'case'>(initial ? 'case' : 'suite')
  const [suite, setSuite] = useState('smoke')
  const [single, setSingle] = useState(initial)
  const [picked, setPicked] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [failure, setFailure] = useState('')
  const suites = useResource<Suite[]>('/suites')
  const cases = useResource<Case[]>('/cases')
  const history = useResource<Run[]>('/runs?limit=1', 2500)
  const selectedId = picked ?? history.data?.[0]?.id
  const detail = useResource<RunDetail>(selectedId ? `/runs/${selectedId}` : null, 1200)
  const suiteInfo = suites.data?.find(item => item.id === suite)
  const busy = submitting || active(detail.data) || active(history.data?.[0])
  const chosen = kind === 'suite' ? suite : single
  const valid = kind === 'suite' ? Boolean(suiteInfo) : Boolean(cases.data?.some(item => item.id === single))

  async function start() {
    setSubmitting(true)
    setFailure('')
    try { const run = await send<Run>('/runs', { kind, id: chosen, environment: 'local' }); setPicked(run.id); history.reload() }
    catch (error) { setFailure(errorMessage(error)) }
    finally { setSubmitting(false) }
  }

  return <><PageHeading title="Test Runner" description="Start a real Pytest execution against the local sandbox." actions={<Link className="button secondary" to="/history"><ClipboardList size={16} /> Execution history</Link>} />
    <div className="grid-runner"><Panel title="Configure execution" description="Choose an approved suite or individual case"><div className="panel-body stack">
      <div className="segmented" role="group" aria-label="Selection type"><button className={kind === 'suite' ? 'selected' : ''} aria-pressed={kind === 'suite'} onClick={() => setKind('suite')}>Test suite</button><button className={kind === 'case' ? 'selected' : ''} aria-pressed={kind === 'case'} onClick={() => setKind('case')}>Individual case</button></div>
      {kind === 'suite' ? <label className="field">Suite<select aria-label="Test suite" value={suite} onChange={event => setSuite(event.target.value)}>{(suites.data ?? []).map(item => <option key={item.id} value={item.id}>{item.name} ({item.total})</option>)}</select></label> :
        <label className="field">Case<select aria-label="Individual case" value={single} onChange={event => setSingle(event.target.value)}><option value="">Select a case</option>{(cases.data ?? []).map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>}
      <div className="setting-inline"><span>Environment</span><Badge status="healthy" text="Local sandbox" /></div>
      <div className="setting-inline"><span>Selected cases</span><strong>{kind === 'suite' ? suiteInfo?.total ?? '—' : valid ? 1 : '—'}</strong></div>
      {(suites.error || cases.error || failure) && <Notice error>{failure || suites.error || cases.error}</Notice>}
      <button className="button primary run-button" disabled={!valid || busy} onClick={() => void start()}><Play size={16} fill="currentColor" />{submitting ? 'Submitting…' : busy ? 'Execution in progress' : 'Run tests'}</button>
    </div></Panel><RunInspector key={selectedId} run={detail.data} loading={detail.loading} error={detail.error} /></div></>
}

export function ExecutionHistory() {
  const [params] = useSearchParams()
  const [offset, setOffset] = useState(0)
  const runId = params.get('run')
  const history = useResource<Run[]>(`/runs?limit=16&offset=${offset}`, 4000)
  const detail = useResource<RunDetail>(runId ? `/runs/${runId}` : null, 1800)
  return <><PageHeading title="Execution History" description={portfolioMode ? 'Inspect recorded runs, results, and failure details.' : 'Inspect persisted runs, results, and failure details.'} actions={!portfolioMode && <Link className="button primary" to="/runner"><Play size={16} /> New run</Link>} />
    {history.error && <Notice error>{history.error}</Notice>}
    <Panel title="Execution history" action={<span className="tag"><ListFilter size={13} /> Most recent first</span>}>
      {history.loading ? <Loading /> : <RunsTable runs={history.data ?? []} />}
      {(offset > 0 || (history.data?.length ?? 0) >= 16) && <div className="pagination"><button className="button secondary small" disabled={offset === 0} onClick={() => setOffset(offset - 16)}><ArrowLeft size={14} /> Previous</button><button className="button secondary small" disabled={(history.data?.length ?? 0) < 16} onClick={() => setOffset(offset + 16)}>Next <ArrowRight size={14} /></button></div>}
    </Panel>{runId && <div className="page-section"><RunInspector key={runId} run={detail.data} error={detail.error} loading={detail.loading} /></div>}</>
}
