import type { ReactNode } from 'react'
import { AlertCircle, ArrowUpRight, Check, ChevronRight, Circle, Clock3, FileSearch, LoaderCircle, Minus, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { duration, label, percent, portfolioMode, runLabel, timestamp, type Run } from './api'

export function PageHeading({ title, description, actions }: { title: string; description: string; actions?: ReactNode }) {
  return <div className="page-heading"><div><h1>{title}</h1><p>{description}</p></div>{actions && <div className="heading-actions">{actions}</div>}</div>
}

export function Panel({ title, description, action, children, className = '' }: { title?: string; description?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}>
    {title && <div className="panel-heading"><div><h2>{title}</h2>{description && <p>{description}</p>}</div>{action}</div>}
    {children}
  </section>
}

export function Notice({ error, children }: { error?: boolean; children: ReactNode }) {
  return <div role={error ? 'alert' : 'status'} className={`notice ${error ? 'notice-error' : ''}`}><AlertCircle size={17} /> <span>{children}</span></div>
}

export function Loading({ text = 'Loading…' }: { text?: string }) {
  return <div role="status" className="loading"><LoaderCircle size={19} className="animate-spin" />{text}</div>
}

export function Empty({ title, body, action }: { title: string; body?: string; action?: ReactNode }) {
  return <div className="empty"><span className="empty-icon"><FileSearch size={22} /></span><h3>{title}</h3>{body && <p>{body}</p>}{action}</div>
}

const statusStyles: Record<string, { tone: string; Icon: typeof Circle }> = {
  completed: { tone: 'green', Icon: Check }, passed: { tone: 'green', Icon: Check }, healthy: { tone: 'green', Icon: Circle },
  failed: { tone: 'red', Icon: X }, error: { tone: 'red', Icon: AlertCircle }, offline: { tone: 'red', Icon: Circle },
  running: { tone: 'blue', Icon: LoaderCircle }, queued: { tone: 'amber', Icon: Clock3 }, skipped: { tone: 'muted', Icon: Minus },
  recorded: { tone: 'blue', Icon: Clock3 },
  New: { tone: 'blue', Icon: Circle }, Open: { tone: 'amber', Icon: Circle }, Confirmed: { tone: 'red', Icon: Circle },
  Resolved: { tone: 'green', Icon: Check }, Retest: { tone: 'blue', Icon: Clock3 }, Closed: { tone: 'muted', Icon: Check },
}

export function Badge({ status, text }: { status: string; text?: string }) {
  const { tone, Icon } = statusStyles[status] ?? { tone: 'muted', Icon: Minus }
  return <span className={`badge ${tone}`}><Icon aria-hidden size={12} className={status === 'running' ? 'animate-spin' : undefined} />{text ?? label(status)}</span>
}

export function Metric({ name, value, note, icon, tone = 'blue' }: { name: string; value: ReactNode; note: string; icon: ReactNode; tone?: string }) {
  return <div className="metric"><div className="metric-top"><span>{name}</span><span className={`metric-icon ${tone}`}>{icon}</span></div><strong>{value}</strong><small>{note}</small></div>
}

export function RunsTable({ runs, compact = false }: { runs: Run[]; compact?: boolean }) {
  if (!runs.length) return portfolioMode ? <Empty title="No recorded executions" /> : <Empty title="No executions yet" body="Run an approved suite to start recording results." action={<Link className="button secondary" to="/runner">Open test runner <ArrowUpRight size={14} /></Link>} />
  return <div className="table-scroll"><table><thead><tr><th>Execution</th><th>Status</th>{!compact && <th>Total</th>}<th>Passed</th><th>Failed</th>{!compact && <th>Skipped</th>}<th>Pass rate</th><th>Duration</th><th aria-label="Details" /></tr></thead>
    <tbody>{runs.map(run => <tr key={run.id}><td><Link className="row-title" to={`/history?run=${run.id}`}>{runLabel(run)}</Link><span className="row-sub">{timestamp(run.created_at)}{!compact && ` · ${run.id.slice(0, 8)}`}</span></td><td><Badge status={run.status} /></td>{!compact && <td>{run.executed}/{run.selected}</td>}<td className="ink-green">{run.passed}</td><td className={run.failed || run.errors ? 'ink-red' : ''}>{run.failed + run.errors}</td>{!compact && <td>{run.skipped}</td>}<td>{percent(run.pass_rate)}</td><td>{duration(run.duration_ms)}</td><td><Link className="icon-button small" to={`/history?run=${run.id}`} aria-label={`Details for ${runLabel(run)} ${run.id.slice(0, 8)}`}><ChevronRight size={16} /></Link></td></tr>)}</tbody></table></div>
}
