import { useState } from 'react'
import { Download, Gauge, PieChart as PieIcon, XCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Area, AreaChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { duration, endpointTimes, label, percent, portfolioMode, runLabel, timestamp, useResource, type Run, type RunDetail } from '../api'
import { Badge, Empty, Loading, Metric, Notice, PageHeading, Panel } from '../components'
import { badgeTone, ChartEmpty } from './charts'

type Recurring = { case_id: string; run_id: string; name: string; module: string; count: number }
const colors = { passed: '#37c797', failed: '#f47786', errors: '#f0ab54', skipped: '#8294af' }
const tooltipStyle = { background: 'var(--panel)', border: '1px solid var(--line)', borderRadius: 8, color: 'var(--text)' }

function ModuleResults({ run }: { run?: RunDetail }) {
  const modules = new Map<string, { module: string; passed: number; failed: number; error: number; skipped: number }>()
  for (const item of run?.results ?? []) {
    const row = modules.get(item.module) ?? { module: item.module, passed: 0, failed: 0, error: 0, skipped: 0 }
    row[item.status] += 1
    modules.set(item.module, row)
  }
  return !modules.size ? <Empty title="No module results available" /> : <div className="table-scroll"><table><thead><tr><th>Module</th><th>Passed</th><th>Failed</th><th>Errors</th><th>Skipped</th></tr></thead><tbody>{[...modules.values()].sort((a, b) => a.module.localeCompare(b.module)).map(row => <tr key={row.module}><td>{label(row.module)}</td><td className="ink-green">{row.passed}</td><td>{row.failed}</td><td>{row.error}</td><td>{row.skipped}</td></tr>)}</tbody></table></div>
}

export function Reports() {
  const history = useResource<Run[]>('/runs?limit=40', 5000)
  const repeating = useResource<Recurring[]>('/analytics/failures?limit=20', 5000)
  const [selection, setSelection] = useState('')
  const [endpointLimit, setEndpointLimit] = useState(6)
  const available = (history.data ?? []).filter(run => run.finished_at)
  const selectedId = selection || available[0]?.id
  const detail = useResource<RunDetail>(selectedId ? `/runs/${selectedId}` : null)
  const run = detail.data
  const segments = run ? Object.entries(colors).map(([name, color]) => ({ name: label(name), color, value: run[name as keyof typeof colors] })) : []
  const trend = [...available].reverse().filter(item => item.pass_rate != null).map(item => ({ date: timestamp(item.created_at, true), rate: item.pass_rate }))
  const timings = endpointTimes(run?.results ?? [])
  const requests = timings.reduce((sum, item) => sum + item.count, 0)
  const average = requests ? timings.reduce((sum, item) => sum + item.count * item.average, 0) / requests : null

  return <><PageHeading title="Reports & Analytics" description="Review actual outcomes and download evidence from completed executions." />
    {(history.error || detail.error) && <Notice error>{history.error || detail.error}</Notice>}
    <Panel className="report-controls"><div className="panel-body report-control-inner"><label className="field">Execution<select aria-label="Report execution" disabled={!available.length} value={selectedId ?? ''} onChange={event => { setSelection(event.target.value); setEndpointLimit(6) }}>
      {!available.length && <option value="">No finished executions</option>}{available.map(item => <option value={item.id} key={item.id}>{runLabel(item)} · {timestamp(item.created_at)} · {item.id.slice(0, 8)}</option>)}
      </select></label><div className="download-group">{Object.entries(run?.reports ?? {}).map(([format, href]) => <a key={format} className="button secondary small" href={href} download={portfolioMode ? `apiforge-recorded-${run?.id}.json` : undefined} aria-label={`Download ${format === 'allure' ? 'Allure results' : format.toUpperCase()}`}><Download size={14} /> {format === 'allure' ? 'Allure ZIP' : format.toUpperCase()}</a>)}</div></div></Panel>
    {history.loading ? <Loading /> : !available.length ? <Panel className="page-section"><Empty title="No reports available yet" body="Run tests to populate the analytics and report downloads." action={<Link to="/runner" className="button primary">Open test runner</Link>} /></Panel> : <>
      {detail.loading ? <Loading text="Loading report…" /> : run && <div className="metrics analytics-metrics"><Metric name="Pass rate" value={percent(run.pass_rate)} icon={<Gauge size={17} />} note={`${run.executed} cases executed`} /><Metric name="Run duration" value={duration(run.duration_ms)} icon={<PieIcon size={17} />} tone="violet" note={`${run.selected} selected cases`} /><Metric name="Average API time" value={duration(average)} icon={<Gauge size={17} />} tone="green" note={`${requests} measured HTTP responses`} /></div>}
      <div className="grid-overview"><Panel title="Historical pass rate" description="Recent runs with recorded case outcomes">{trend.length ? <div className="chart chart-trend"><ResponsiveContainer width="100%" height="100%"><AreaChart data={trend} margin={{ top: 8, right: 14, bottom: 0, left: -13 }}><CartesianGrid vertical={false} stroke="var(--line)" strokeDasharray="4 5" /><XAxis dataKey="date" tick={badgeTone} minTickGap={50} axisLine={false} tickLine={false} /><YAxis domain={[0, 100]} tick={badgeTone} tickFormatter={value => `${value}%`} axisLine={false} tickLine={false} /><Tooltip contentStyle={tooltipStyle} /><Area dataKey="rate" type="monotone" stroke="#5090ff" fill="#234e85" fillOpacity={0.24} name="Pass rate (%)" dot={{ r: 4 }} isAnimationActive={false} /></AreaChart></ResponsiveContainer></div> : <ChartEmpty text="No case outcomes to chart." />}</Panel>
        <Panel title="Outcome distribution" description="Selected execution"><div className="distribution">{run?.executed ? <><div className="chart donut"><ResponsiveContainer width="100%" height="100%"><PieChart><Pie data={segments.filter(item => item.value > 0)} dataKey="value" nameKey="name" innerRadius="63%" outerRadius="92%" stroke="none" paddingAngle={segments.filter(item => item.value > 0).length > 1 ? 3 : 0} isAnimationActive={false}>{segments.filter(item => item.value > 0).map(item => <Cell key={item.name} fill={item.color} />)}</Pie><Tooltip contentStyle={tooltipStyle} /></PieChart></ResponsiveContainer><div className="donut-number"><strong>{run.executed}</strong><span>Cases</span></div></div><div className="chart-legend">{segments.map(item => <span key={item.name}><i style={{ backgroundColor: item.color }} />{item.name}<strong>{item.value}</strong></span>)}</div></> : <ChartEmpty text="No results for this execution." />}</div></Panel></div>
      <div className="grid-overview below-grid"><Panel title="Endpoint response times" description="Requests grouped by method and path" action={timings.length > 6 ? <button className="button secondary small" onClick={() => setEndpointLimit(endpointLimit === 6 ? timings.length : 6)}>{endpointLimit === 6 ? 'Show all' : 'Show fewer'}</button> : undefined}>
        {!timings.length ? <Empty title="No HTTP timings reported" /> : <div className="table-scroll"><table><thead><tr><th>Endpoint</th><th>Samples</th><th>Average</th><th>Maximum</th></tr></thead><tbody>{timings.slice(0, endpointLimit).map(row => <tr key={row.endpoint}><td><code>{row.endpoint}</code></td><td>{row.count}</td><td>{duration(row.average)}</td><td>{duration(row.maximum)}</td></tr>)}</tbody></table></div>}</Panel>
        <Panel title="Frequently failing cases" description="Failed and errored cases in the last 20 completed runs">{repeating.error ? <Notice error>{repeating.error}</Notice> : repeating.loading ? <Loading /> : !repeating.data?.length ? <Empty title="No failures in the recent runs" /> : <ul className="failure-list">{repeating.data.slice(0, 6).map(item => <li key={item.case_id}><XCircle size={16} /><div><Link to={`/history?run=${item.run_id}`}>{item.name}</Link><p>{label(item.module)}</p></div><Badge status="failed" text={`${item.count} ${item.count === 1 ? 'run' : 'runs'}`} /></li>)}</ul>}</Panel></div>
      <div className="page-section"><Panel title="Results by module" description="Selected execution"><ModuleResults run={run} /></Panel></div>
    </>}
  </>
}
