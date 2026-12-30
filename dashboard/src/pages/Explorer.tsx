import { useState } from 'react'
import { Braces, Code2, Copy, LockKeyhole, Send, Timer } from 'lucide-react'
import { Link } from 'react-router-dom'
import { duration, errorMessage, portfolioMode, send, useResource, type Endpoint, type ExplorerResult } from '../api'
import { Empty, Loading, Notice, PageHeading, Panel } from '../components'

const requestTabs = ['Parameters', 'Headers', 'Body', 'Authorization'] as const
const fieldLabels: Record<string, string> = { roomid: 'Room ID', checkin: 'Check-in', checkout: 'Check-out' }

function RequestForm({ endpoints }: { endpoints: Endpoint[] }) {
  const [endpointId, setEndpoint] = useState(endpoints[0].id)
  const endpoint = endpoints.find(item => item.id === endpointId) ?? endpoints[0]
  const [params, setParams] = useState<Record<string, string>>({})
  const [accept, setAccept] = useState('application/json')
  const [requestTab, setRequestTab] = useState<typeof requestTabs[number]>('Parameters')
  const [responseTab, setResponseTab] = useState<'Body' | 'Headers'>('Body')
  const [body, setBody] = useState('')
  const [response, setResponse] = useState<ExplorerResult | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)

  function choose(id: string) {
    const next = endpoints.find(item => item.id === id)!
    setEndpoint(id)
    setParams(next.path.includes('{roomid}') || next.id === 'summary' ? { roomid: '1' } : {})
    setBody(next.method === 'POST' ? '{\n  "token": "{{sandbox_session}}"\n}' : '')
    setRequestTab(next.method === 'POST' ? 'Body' : 'Parameters')
    setResponse(null)
    setError('')
  }

  async function execute(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setCopied(false)
    setResponse(null)
    setBusy(true)
    try {
      const payload = body ? JSON.parse(body) : null
      const data = await send<ExplorerResult>('/explorer/requests', {
        endpoint: endpoint.id, method: endpoint.method, authentication: endpoint.authentication,
        params: Object.fromEntries(Object.entries(params).filter(([, value]) => value.trim()).map(([key, value]) => [key, value.trim()])),
        accept, body: payload,
      })
      setResponse(data)
      setResponseTab('Body')
    } catch (error) { setError(error instanceof SyntaxError ? 'Enter a valid JSON object in the request body.' : errorMessage(error)) }
    finally { setBusy(false) }
  }

  async function copy(text: string) {
    try { await navigator.clipboard.writeText(text); setCopied(true) }
    catch { setError('Could not copy to the clipboard.') }
  }

  const responseBody = response?.body != null ? JSON.stringify(response.body, null, 2) : ''
  const route = endpoint.path.includes('{roomid}') ? endpoint.path.replace('{roomid}', params.roomid || '{roomid}') : endpoint.path

  return <div className="grid-explorer">
    <Panel title="Request" description="Select an approved local endpoint">
      <form onSubmit={execute} className="panel-body stack explorer-form">
        <div className="endpoint-selector"><label className="field method-field">Method<select aria-label="HTTP method" value={endpoint.method} disabled={busy} onChange={event => { const first = endpoints.find(item => item.method === event.target.value); if (first) choose(first.id) }}><option value="GET">GET</option><option value="POST">POST</option></select></label><label className="field">Endpoint<select aria-label="Approved endpoint" value={endpoint.id} disabled={busy} onChange={event => choose(event.target.value)}>{endpoints.map(item => <option key={item.id} value={item.id}>{item.name} ({item.method})</option>)}</select></label></div>
        <div className="endpoint-preview mono"><Code2 size={15} /><span>http://127.0.0.1:{endpoint.port}{route}</span></div>
        <div className="tab-row" role="group" aria-label="Request section">{requestTabs.map(tab => <button type="button" key={tab} className={tab === requestTab ? 'tab-current' : ''} aria-pressed={tab === requestTab} onClick={() => setRequestTab(tab)}>{tab}</button>)}</div>
        {requestTab === 'Parameters' && (endpoint.params.length ? <div className="stack">{endpoint.params.map(key => <label className="field" key={key}>{fieldLabels[key] ?? key}<input value={params[key] ?? ''} onChange={event => setParams(previous => ({ ...previous, [key]: event.target.value }))} placeholder={key === 'roomid' ? '1' : 'YYYY-MM-DD'} /></label>)}</div> : <p className="quiet">This endpoint has no parameters.</p>)}
        {requestTab === 'Headers' && <label className="field">Accept<select value={accept} onChange={event => setAccept(event.target.value)}><option value="application/json">application/json</option><option value="*/*">*/*</option></select></label>}
        {requestTab === 'Body' && (endpoint.method === 'POST' ? <label className="field">JSON request body<textarea className="mono" rows={6} value={body} spellCheck={false} onChange={event => setBody(event.target.value)} /><small>Use the sandbox session placeholder. The backend handles the live token.</small></label> : <p className="quiet">GET requests are sent without a body.</p>)}
        {requestTab === 'Authorization' && <div className="auth-note"><LockKeyhole size={18} /><div><strong>{endpoint.authentication === 'sandbox' ? 'Managed sandbox session' : 'No authentication'}</strong><p>{endpoint.authentication === 'sandbox' ? 'The backend creates and closes a local session for this request.' : 'This request uses an anonymous connection to the local target.'}</p></div></div>}
        {error && <Notice error>{error}</Notice>}<button className="button primary" disabled={busy} type="submit"><Send size={16} /> {busy ? 'Sending…' : 'Send request'}</button>
      </form>
    </Panel>
    <Panel title="Response" description="HTTP response returned by the local target" className="response-panel">
      {busy ? <Loading text="Waiting for the target…" /> : !response ? <Empty title="Send a request to see its response" body="Status, response time, headers and JSON will appear here." /> : <div className="panel-body response-body">
        <div className="response-metrics"><span className={`badge ${response.status < 400 ? 'green' : 'red'}`}>HTTP {response.status}</span><span><Timer size={14} />{duration(response.elapsed_ms)}</span><span><Braces size={14} />{response.size_bytes.toLocaleString()} bytes</span></div>
        <div className="tab-row" role="group" aria-label="Response section">{(['Body', 'Headers'] as const).map(tab => <button key={tab} className={tab === responseTab ? 'tab-current' : ''} aria-pressed={tab === responseTab} onClick={() => setResponseTab(tab)}>{tab}</button>)}</div>
        {responseTab === 'Body' ? responseBody ? <div className="code-wrapper"><button className="icon-button code-copy" aria-label="Copy JSON response" onClick={() => void copy(responseBody)}><Copy size={16} /></button><pre className="code-block" aria-label="JSON response">{responseBody}</pre>{copied && <span className="sr-only" role="status">Copied JSON</span>}</div> : <p className="quiet">{response.note ?? 'The target returned an empty body.'}</p> : <div className="table-scroll"><table><thead><tr><th>Header</th><th>Value</th></tr></thead><tbody>{Object.entries(response.headers).map(([key, value]) => <tr key={key}><td><code>{key}</code></td><td>{value}</td></tr>)}</tbody></table></div>}
      </div>}
    </Panel>
  </div>
}

export function Explorer() {
  const endpoints = useResource<Endpoint[]>(portfolioMode ? null : '/explorer/endpoints')
  if (portfolioMode) return <><PageHeading title="API Explorer" description="Review the request surface used in the local sandbox." /><Panel><Empty title="Explorer is read-only" body="This portfolio shows recorded evidence. Review the approved operations in the API documentation." action={<Link to="/docs" className="button primary">Open API documentation</Link>} /></Panel></>
  return <><PageHeading title="API Explorer" description="Send real HTTP requests to approved Restful Booker endpoints." />{endpoints.error ? <Notice error>{endpoints.error}</Notice> : endpoints.loading ? <Loading /> : endpoints.data?.length ? <RequestForm endpoints={endpoints.data} /> : <Empty title="No approved endpoints available" />}</>
}
