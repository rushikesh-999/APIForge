import { ArrowDownRight, ArrowRight, ArrowUpRight, CheckCircle2, ClipboardCheck, Clock3, Gauge, Play, Server, Timer, XCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { badgeTone, ChartEmpty } from './charts'
import { Badge, Empty, Loading, Metric, Notice, PageHeading, Panel, RunsTable } from '../components'
import { duration, label, percent, portfolioMode, runLabel, timestamp, useResource, type Case, type Recording, type Run, type RunDetail, type TargetHealth } from '../api'

export function Overview({ health, healthError }: { health?: TargetHealth; healthError?: string }) {
  const runs = useResource<Run[]>('/runs?limit=12', 4000)
  const cases = useResource<Case[]>('/cases')
  const recording = useResource<Recording>(portfolioMode ? '/recording' : null)
  const completed = (runs.data ?? []).filter(run => run.status === 'completed' && run.executed > 0)
  const latest = completed[0]
  const lastRun = runs.data?.[0]
  const recentFailed = completed.find(run => run.failed + run.errors > 0)
  const latestDetail = useResource<RunDetail>(latest ? `/runs/${latest.id}` : null)
  const failures = useResource<RunDetail>(recentFailed ? `/runs/${recentFailed.id}` : null)
  const requests = latestDetail.data?.results.flatMap(result => result.http) ?? []
  const average = requests.length ? requests.reduce((sum, item) => sum + item.elapsed_ms, 0) / requests.length : null
  const modules = Object.entries((cases.data ?? []).reduce<Record<string, number>>((totals, item) => {
    totals[item.module] = (totals[item.module] ?? 0) + 1
    return totals
  }, {})).sort((a, b) => b[1] - a[1])
  const moduleMax = Math.max(1, ...modules.map(([, count]) => count))
  const trend = [...completed].reverse().map(run => ({ date: timestamp(run.created_at, true), rate: run.pass_rate }))
  const healthy = Boolean(health?.healthy && !healthError)
  const previous = completed.slice(1).find(run => run.kind === latest?.kind && run.selection_id === latest?.selection_id)
  const delta = latest?.pass_rate != null && previous?.pass_rate != null ? Number((latest.pass_rate - previous.pass_rate).toFixed(1)) : null

  return <>
    <PageHeading title="Overview" description={portfolioMode ? 'Review coverage and previously recorded API test executions.' : 'Monitor API health, coverage, and real test executions.'} actions={portfolioMode ? <Link to="/history" className="button primary"><ArrowRight size={16} /> View recorded runs</Link> : <Link to="/runner" className="button primary"><Play size={16} fill="currentColor" /> Run tests</Link>} />
    <section className="target-banner"><span className="target-icon"><Server size={24} strokeWidth={1.7} /></span><div><span className="eyebrow">Application under test</span><h2>Restful Booker Platform <span className="version">2.2</span></h2><p>{portfolioMode ? `Captured from the local Docker sandbox${recording.data ? ` · ${timestamp(recording.data.recorded_at)}` : ''}` : 'Local Docker sandbox · 6 API services'}</p></div><div className="target-side">{portfolioMode ? <Badge status="recorded" text="Recorded results" /> : <Badge status={health || healthError ? healthy ? 'healthy' : 'offline' : 'queued'} text={health || healthError ? healthy ? 'Healthy' : 'Unavailable' : 'Checking'} />}<Link to="/settings">Environment details <ArrowUpRight size={13} /></Link></div></section>
    {(runs.error || cases.error) && <Notice error>{runs.error || cases.error}</Notice>}
    <div className="metrics">
      <Metric name="Test cases" value={cases.data?.length ?? '—'} note="Approved Pytest cases" icon={<ClipboardCheck size={17} />} />
      <Metric name="Latest pass rate" value={percent(latest?.pass_rate ?? null)} note={delta == null ? latest ? `${runLabel(latest)} · ${latest.executed} cases` : 'Awaiting first run' : `${delta >= 0 ? '+' : ''}${delta} points vs same selection`} icon={delta != null && delta < 0 ? <ArrowDownRight size={17} /> : <Gauge size={17} />} tone="violet" />
      <Metric name="Passed" value={latest?.passed ?? '—'} note={latest ? `${latest.skipped} skipped` : 'Latest completed run'} icon={<CheckCircle2 size={17} />} tone="green" />
      <Metric name="Failed or errored" value={latest ? latest.failed + latest.errors : '—'} note={latest ? `${latest.errors} execution errors` : 'Latest completed run'} icon={<XCircle size={17} />} tone="red" />
      <Metric name="Avg. API time" value={duration(average)} note={requests.length ? `${requests.length} HTTP responses` : 'Latest completed run'} icon={<Timer size={17} />} tone="blue" />
    </div>
    <div className="grid-overview">
      <Panel title="Execution trend" description="Pass rate across recent completed runs" action={<Link to="/reports" className="text-link">Analytics <ArrowRight size={14} /></Link>}>
        {lastRun && <div className="trend-meta"><span><Clock3 size={14} /> Last run {timestamp(lastRun.created_at)}</span><span><Timer size={14} /> {duration(latest?.duration_ms ?? null)}</span></div>}
        {runs.loading ? <Loading /> : trend.length === 0 ? <ChartEmpty text="Pass rates will appear after the first completed run." /> : <div className="chart chart-trend"><ResponsiveContainer width="100%" height="100%"><AreaChart data={trend} margin={{ top: 10, right: 14, left: -13, bottom: 2 }}>
          <defs><linearGradient id="passFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#478bff" stopOpacity={0.28} /><stop offset="95%" stopColor="#478bff" stopOpacity={0.02} /></linearGradient></defs>
          <CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="4 5" /><YAxis domain={[0, 100]} tickFormatter={value => `${value}%`} tick={badgeTone} axisLine={false} tickLine={false} /><XAxis dataKey="date" tick={badgeTone} tickLine={false} axisLine={false} minTickGap={45} /><Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 8, color: 'var(--text)' }} /><Area type="monotone" dataKey="rate" name="Pass rate (%)" stroke="#5090ff" strokeWidth={2.5} fill="url(#passFill)" dot={{ r: 4 }} isAnimationActive={false} />
        </AreaChart></ResponsiveContainer></div>}
      </Panel>
      <Panel title="Module coverage" description="Available automated cases by module" action={<Link to="/cases" className="text-link" aria-label="View test case catalogue"><ArrowUpRight size={16} /></Link>}>
        {cases.loading ? <Loading /> : !modules.length ? <Empty title="No case catalogue available" /> : <div className="coverage">{modules.map(([name, count], index) => <div className="coverage-row" key={name}><span>{label(name)}</span><div className="coverage-track"><span style={{ width: `${count / moduleMax * 100}%`, opacity: 1 - index * 0.06 }} /></div><strong>{count}</strong></div>)}</div>}
      </Panel>
    </div>
    <div className="grid-overview below-grid"><Panel title="Recent executions" description={portfolioMode ? 'Executions included in the recording' : 'Latest activity from the local runner'} action={<Link to="/history" className="text-link">View history <ArrowRight size={14} /></Link>}>{runs.loading ? <Loading /> : <RunsTable runs={(runs.data ?? []).slice(0, 5)} compact />}</Panel>
      <Panel title="Recent failures" description="Latest completed run with failed cases">{failures.loading ? <Loading /> : failures.error ? <Notice error>{failures.error}</Notice> : failures.data ? <ul className="failure-list">{failures.data.results.filter(row => row.status === 'failed' || row.status === 'error').slice(0, 5).map(row => <li key={row.id}><XCircle size={16} /><div><Link to={`/history?run=${failures.data!.id}`}>{row.name}</Link><p>{row.issues[0]?.reason ?? 'Inspect the run for details.'}</p></div></li>)}</ul> : <Empty title="No failed cases recorded" body="Failed cases will appear here when reported by Pytest." />}</Panel></div>
  </>
}
