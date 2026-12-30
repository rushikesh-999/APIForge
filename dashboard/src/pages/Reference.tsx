import { BookOpen, ExternalLink, Globe2, LockKeyhole, Moon, Server, Sun } from 'lucide-react'
import { Link } from 'react-router-dom'
import { label, portfolioMode, timestamp, useResource, type Endpoint, type Recording, type Settings, type TargetHealth } from '../api'
import { Badge, Loading, Notice, PageHeading, Panel } from '../components'

const upstream = 'https://github.com/mwinteringham/restful-booker-platform/tree/60865403c827cb880187c71d7ad03c951e8d4f2c'
const postman = 'https://www.postman.com/automation-in-testing/restful-booker-collections/documentation/ci13ds3/restful-booker-platform'
const modules = [
  { name: 'Auth', port: 3004, routes: 'POST /auth/login · POST /auth/validate · POST /auth/logout', detail: 'Valid login issues the token cookie. Validation and logout accept a token in the JSON body.' },
  { name: 'Rooms', port: 3001, routes: 'GET, POST /room/ · GET, PUT, DELETE /room/{id}', detail: 'Read the inventory or apply date filters. Write operations require an administrator session.' },
  { name: 'Bookings', port: 3000, routes: 'GET, POST /booking/ · GET, PUT, DELETE /booking/{id} · GET /booking/summary · GET /booking/unavailable', detail: 'The public summary and availability endpoints provide dates. Booking lists, details, and updates require a session.' },
  { name: 'Messages', port: 3006, routes: 'GET, POST /message/ · GET, DELETE /message/{id} · GET /message/count · PUT /message/{id}/read', detail: 'Guests can send enquiries. Marking an enquiry read and deleting it require a session.' },
  { name: 'Branding', port: 3002, routes: 'GET, PUT /branding/', detail: 'Read property details publicly. Changes require a session.' },
  { name: 'Report', port: 3005, routes: 'GET /report/ · GET /report/room/{id}', detail: 'The individual room calendar is public. The aggregate report requires a session.' },
]

export function ApiDocs() {
  const inventory = useResource<Endpoint[]>('/explorer/endpoints')
  return <><PageHeading title="API Documentation" description="Reference for the pinned Restful Booker Platform target." actions={!portfolioMode && <Link className="button primary" to="/explorer"><Globe2 size={16} /> Open Explorer</Link>} />
    <Panel title="Target application" action={<span className="tag">Release 2.2</span>}><div className="panel-body doc-intro"><div><p>Restful Booker Platform is an upstream training application by Mark Winteringham and contributors. APIForge tests the upstream services over HTTP and keeps its own execution history.</p><code className="muted">60865403c827cb880187c71d7ad03c951e8d4f2c</code></div><div className="stack links-stack"><a className="text-link" href={upstream} target="_blank" rel="noreferrer"><BookOpen size={15} /> Upstream source <ExternalLink size={13} /></a><a className="text-link" href={postman} target="_blank" rel="noreferrer">Maintainer’s Postman docs <ExternalLink size={13} /></a></div></div></Panel>
    <div className="page-section"><Panel title="Approved Explorer operations" description="The backend controls the allowed methods and local destinations.">
      {inventory.error ? <Notice error>{inventory.error}</Notice> : inventory.loading ? <Loading /> : <div className="table-scroll"><table><thead><tr><th>Operation</th><th>Method and path</th><th>Authentication</th><th>Input</th><th>Response example</th></tr></thead><tbody>{(inventory.data ?? []).map(row => <tr key={row.id}><td>{row.name}</td><td><span className="tag method-tag">{row.method}</span> <code>{row.path}</code></td><td>{row.authentication === 'sandbox' ? 'Managed session' : 'Public'}</td><td>{row.params.join(', ') || (row.method === 'POST' ? 'JSON session placeholder' : '—')}</td><td><code className="break-all">{row.example}</code></td></tr>)}</tbody></table></div>}
    </Panel></div>
    <div className="page-section"><Panel title="Direct service inventory" description="Paths from the pinned upstream controllers. Host ports refer to 127.0.0.1." ><div className="service-list">{modules.map(item => <div className="service-row" key={item.name}><div><Server size={17} /><strong>{item.name}</strong><span className="tag">:{item.port}</span></div><div><code>{item.routes}</code><p>{item.detail}</p></div></div>)}</div></Panel></div>
  </>
}

export function SettingsPage({ health, healthError, theme, onTheme }: { health?: TargetHealth; healthError?: string; theme: 'dark' | 'light'; onTheme: (theme: 'dark' | 'light') => void }) {
  const settings = useResource<Settings>(portfolioMode ? null : '/settings')
  const recording = useResource<Recording>(portfolioMode ? '/recording' : null)
  const value = settings.data
  return <><PageHeading title="Settings" description={portfolioMode ? 'Inspect the recording source and set your dashboard appearance.' : 'Inspect the local test environment and set your dashboard appearance.'} />
    {(settings.error || healthError || recording.error) && <Notice error>{settings.error || healthError || recording.error}</Notice>}
    <div className="settings-grid"><Panel title="Environment" description={portfolioMode ? 'Recorded test evidence' : 'Configuration reported by the execution engine'}>{portfolioMode ? recording.loading ? <Loading /> : <div className="panel-body settings-list">
      <div><span>Recorded application</span><strong>{recording.data?.target ?? 'Unavailable'}</strong></div>
      <div><span>Execution mode</span><Badge status="recorded" text="Read-only portfolio" /></div>
      <div><span>Latest recorded execution</span><strong>{timestamp(recording.data?.recorded_at ?? null)}</strong></div>
      <p className="quiet"><LockKeyhole size={14} /> The snapshot contains completed local executions.</p>
    </div> : settings.loading ? <Loading /> : <div className="panel-body settings-list">
      <div><span>Target application</span><strong>{value?.target ?? 'Unavailable'}</strong></div><div><span>Approved environment</span><strong>{value ? label(value.environment) : '—'}</strong></div><div><span>Execution mode</span><Badge status={value ? 'healthy' : 'offline'} text={value ? 'Local live execution' : 'Unavailable'} /></div>
      <div><span>Pytest execution limit</span><strong>{value ? `${value.run_timeout_seconds} seconds` : '—'}</strong></div><div><span>API request timeout</span><strong>{value ? `${value.request_timeout_seconds} seconds` : '—'}</strong></div><div><span>Response-time budget</span><strong>{value ? `${value.response_budget_ms.toLocaleString()} ms` : '—'}</strong></div><div><span>Run rate limit</span><strong>{value ? `${value.run_rate_limit} starts / ${value.run_rate_window_seconds} seconds` : '—'}</strong></div>
      <p className="quiet"><LockKeyhole size={14} /> Local addresses and credentials are configured on the backend.</p></div>}</Panel>
      <Panel title="Appearance" description="Saved in this browser"><div className="panel-body theme-choices"><button onClick={() => onTheme('dark')} aria-pressed={theme === 'dark'} className={theme === 'dark' ? 'chosen' : ''}><Moon size={19} /> Dark</button><button onClick={() => onTheme('light')} aria-pressed={theme === 'light'} className={theme === 'light' ? 'chosen' : ''}><Sun size={19} /> Light</button></div></Panel></div>
    {!portfolioMode && <div className="page-section"><Panel title="Target health probes" description="Checked directly by the FastAPI backend" action={health && <Badge status={health.healthy && !healthError ? 'healthy' : 'offline'} text={health.healthy && !healthError ? 'Healthy' : 'Unavailable'} />}>{health ? <div className="table-scroll"><table><thead><tr><th>Probe</th><th>HTTP status</th><th>Health</th></tr></thead><tbody>{health.checks.map(check => <tr key={check.url}><td><code>{check.url}</code></td><td>{check.status_code ?? '—'}</td><td><Badge status={check.healthy ? 'healthy' : 'offline'} />{check.reason && <span className="row-sub">{check.reason}</span>}</td></tr>)}</tbody></table></div> : healthError ? <Notice error>Target probes are unavailable.</Notice> : <Loading text="Checking target…" />}</Panel></div>}
  </>
}
