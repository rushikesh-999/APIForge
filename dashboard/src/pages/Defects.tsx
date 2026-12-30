import { useState } from 'react'
import { Bug, Link2, Plus, X } from 'lucide-react'
import { Link, useSearchParams } from 'react-router-dom'
import { errorMessage, label, portfolioMode, send, timestamp, useResource, type Case, type Defect, type DefectStatus } from '../api'
import { Badge, Empty, Loading, Notice, PageHeading, Panel } from '../components'

const statuses: DefectStatus[] = ['New', 'Open', 'Confirmed', 'Resolved', 'Retest', 'Closed']
const modules = ['auth', 'rooms', 'bookings', 'message', 'branding', 'report', 'availability', 'integration', 'boundaries', 'schemas', 'response_times']

function DefectForm({ cases, run, testCase, onClose, onSaved }: { cases: Case[]; run: string; testCase: string; onClose: () => void; onSaved: () => void }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const related = cases.find(item => item.id === testCase)
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const input = Object.fromEntries(new FormData(event.currentTarget))
    setError(''); setBusy(true)
    try { await send<Defect>('/defects', { ...input, run_id: input.run_id || null, case_id: input.case_id || null }); onSaved() }
    catch (error) { setError(errorMessage(error)) }
    finally { setBusy(false) }
  }
  return <Panel title="Record a defect" description="Record verified behavior and link the supporting execution when available." action={<button className="icon-button" aria-label="Close defect form" onClick={onClose}><X size={17} /></button>}>
    <form className="panel-body form-grid" onSubmit={submit}>
      <label className="field span-all">Title<input name="title" required minLength={3} maxLength={160} autoFocus /></label>
      <label className="field">Module<select name="module" defaultValue={related?.module ?? 'rooms'}>{modules.map(item => <option key={item} value={item}>{label(item)}</option>)}</select></label>
      <label className="field">Severity<select name="severity" defaultValue="Medium">{['Critical', 'High', 'Medium', 'Low'].map(value => <option key={value}>{value}</option>)}</select></label>
      <label className="field">Priority<select name="priority" defaultValue="Medium">{['High', 'Medium', 'Low'].map(value => <option key={value}>{value}</option>)}</select></label>
      <label className="field">Execution ID <small>Optional</small><input name="run_id" defaultValue={run} className="mono" /></label>
      <label className="field span-all">Related test case <small>Optional</small><select name="case_id" defaultValue={testCase}><option value="">No test case</option>{testCase && !related && <option value={testCase}>{testCase}</option>}{cases.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      <label className="field span-all">Reproduction steps<textarea rows={3} name="steps" required maxLength={4000} /></label>
      <label className="field">Expected behavior<textarea rows={3} name="expected" required maxLength={4000} defaultValue={related?.expected_behavior ?? ''} /></label>
      <label className="field">Actual behavior<textarea rows={3} name="actual" required maxLength={4000} /></label>
      <label className="field span-all">Supporting evidence <small>Optional. Use sanitized observations.</small><textarea rows={2} name="evidence" maxLength={4000} /></label>
      {error && <div className="span-all"><Notice error>{error}</Notice></div>}
      <div className="span-all form-actions"><button type="button" className="button secondary" onClick={onClose}>Cancel</button><button type="submit" className="button primary" disabled={busy}>{busy ? 'Saving…' : 'Save defect'}</button></div>
    </form>
  </Panel>
}

export function Defects() {
  const [parameters, setParameters] = useSearchParams()
  const linkedRun = parameters.get('run') ?? ''
  const linkedCase = parameters.get('case') ?? ''
  const [showForm, setShowForm] = useState(Boolean(linkedRun || linkedCase))
  const [filter, setFilter] = useState('')
  const [failure, setFailure] = useState('')
  const [updating, setUpdating] = useState<string | null>(null)
  const [offset, setOffset] = useState(0)
  const resource = useResource<Defect[]>(`/defects?limit=30&offset=${offset}`)
  const cases = useResource<Case[]>('/cases')
  const visible = (resource.data ?? []).filter(defect => !filter || defect.status === filter)

  const close = () => { setShowForm(false); setParameters({}, { replace: true }) }
  async function update(id: string, status: DefectStatus) {
    setUpdating(id); setFailure('')
    try { await send<Defect>(`/defects/${id}`, { status }, 'PATCH'); resource.reload() }
    catch (error) { setFailure(errorMessage(error)) }
    finally { setUpdating(null) }
  }

  return <><PageHeading title="Defect Tracker" description={portfolioMode ? 'Review verified defects included in the recording.' : 'Record verified issues and track them through retest and closure.'} actions={!portfolioMode && <button className="button primary" onClick={() => setShowForm(true)}><Plus size={17} /> New defect</button>} />
    {!portfolioMode && showForm && <div className="page-section">{cases.loading && linkedCase ? <Loading /> : <DefectForm cases={cases.data ?? []} run={linkedRun} testCase={linkedCase} onClose={close} onSaved={() => { close(); setFilter(''); setOffset(0); resource.reload() }} />}</div>}
    {(resource.error || failure) && <Notice error>{resource.error || failure}</Notice>}
    <Panel title="Defects" description={portfolioMode ? 'Selected records from the local workspace' : 'Manually recorded in the local workspace'} action={<select aria-label="Filter defect status" value={filter} onChange={event => setFilter(event.target.value)}><option value="">All statuses</option>{statuses.map(status => <option key={status}>{status}</option>)}</select>}>
      {resource.loading ? <Loading /> : !visible.length ? <Empty title={filter ? 'No defects match this status' : 'No defects recorded'} body="Open a failed result to link evidence, or record an issue manually." /> : <div className="defect-list">{visible.map(item => <details key={item.id} className="result-row defect-row"><summary><span><Bug size={17} /><span>{item.title}<small>{label(item.module)} · {item.severity} severity · {timestamp(item.created_at)}</small></span></span><Badge status={item.status} /></summary>
        <div className="result-body"><div className="defect-meta"><span>Priority <strong>{item.priority}</strong></span><span>Environment <strong>{label(item.environment)}</strong></span><code>{item.id.slice(0, 8)}</code>{item.run_id && <Link className="text-link" to={`/history?run=${item.run_id}`}><Link2 size={14} /> Linked execution</Link>}</div>
        {item.case_id && <code className="break-all muted">{item.case_id}</code>}<p className="preserve"><strong>Reproduction steps</strong><br />{item.steps}</p><div className="comparison"><div><span>Expected</span><p>{item.expected}</p></div><div><span>Actual</span><p>{item.actual}</p></div></div>{item.evidence && <p className="preserve"><strong>Evidence</strong><br />{item.evidence}</p>}
        {!portfolioMode && <label className="field status-field">Defect status<select aria-label={`Status for ${item.title}`} value={item.status} disabled={updating === item.id} onChange={event => void update(item.id, event.target.value as DefectStatus)}>{statuses.map(status => <option key={status}>{status}</option>)}</select></label>}</div></details>)}</div>}
      {(offset > 0 || (resource.data?.length ?? 0) >= 30) && <div className="pagination"><button className="button secondary small" disabled={offset === 0} onClick={() => setOffset(offset - 30)}>Previous</button><button className="button secondary small" disabled={(resource.data?.length ?? 0) < 30} onClick={() => setOffset(offset + 30)}>Next</button></div>}
    </Panel></>
}
