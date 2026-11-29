import { CircleCheck, Filter, House, Landmark, Layers, Receipt, Search, Undo2, X } from 'lucide-react'
import { useMemo, useState } from 'react'
import { api, fmtDateTime, type ExceptionItem } from '../api'
import { Card, Empty, Segmented, StatusPill, Table, Td, TypeBadge } from '../components/ui'
import { useApi, useRefresh } from '../hooks'

type TypeFilter = 'All' | 'Invoice' | 'Loan' | 'Mortgage'
type StatusFilter = 'All' | 'Open' | 'Resolved'

export default function Exceptions() {
  const { version, bump } = useRefresh()
  const { data } = useApi(api.exceptions, [version])
  const [type, setType] = useState<TypeFilter>('All')
  const [status, setStatus] = useState<StatusFilter>('Open')
  const [rule, setRule] = useState('All')
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const items = useMemo(() => data?.items ?? [], [data])
  const rules = useMemo(() => ['All', ...new Set(items.filter((e) => type === 'All' || e.type === type).map((e) => e.rule))], [items, type])
  const shown = items.filter((e) =>
    (type === 'All' || e.type === type) && (status === 'All' || e.status === status) &&
    (rule === 'All' || e.rule === rule) &&
    (!q || `${e.id} ${e.reason} ${e.key}`.toLowerCase().includes(q.toLowerCase())))
  const counts = { open: items.filter((e) => e.status === 'Open').length, resolved: items.filter((e) => e.status === 'Resolved').length }

  const toggle = async (e: ExceptionItem) => {
    setBusy(e.key)
    try { await api.setStatus(e.key, e.status === 'Open' ? 'Resolved' : 'Open'); bump() } finally { setBusy(null) }
  }

  return (
    <div className="space-y-4">
      {/* Filters, one row above the table */}
      <Card className="flex flex-wrap items-center gap-3 p-3">
        <Segmented<TypeFilter> value={type} onChange={(v) => { setType(v); setRule('All') }} options={[
          { value: 'All', label: 'All', icon: Layers }, { value: 'Invoice', label: 'Invoices', icon: Receipt },
          { value: 'Loan', label: 'Loans', icon: Landmark }, { value: 'Mortgage', label: 'Mortgages', icon: House }]} />
        <Segmented<StatusFilter> value={status} onChange={setStatus} options={[
          { value: 'Open', label: `Open · ${counts.open}` }, { value: 'Resolved', label: `Resolved · ${counts.resolved}` },
          { value: 'All', label: 'All' }]} />
        <label className="flex items-center gap-2 rounded-xl border border-line bg-surface-2 px-3 py-1.5 text-[13px] text-ink-2">
          <Filter size={14} />
          <select value={rule} onChange={(e) => setRule(e.target.value)} className="bg-transparent text-ink outline-none">
            {rules.map((r) => <option key={r} value={r}>{r === 'All' ? 'All rules' : r}</option>)}
          </select>
        </label>
        <label className="ml-auto flex min-w-[220px] flex-1 items-center gap-2 rounded-xl border border-line bg-surface-2 px-3 py-1.5 text-[13px] sm:flex-none">
          <Search size={14} className="text-muted" />
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search ID or reason"
            className="w-full bg-transparent text-ink outline-none placeholder:text-muted" />
          {q && <button onClick={() => setQ('')} aria-label="Clear search"><X size={14} className="text-muted" /></button>}
        </label>
      </Card>

      <Card>
        <div className="flex items-center justify-between px-5 pt-4 text-[13px] text-ink-2">
          <span><span className="font-semibold text-ink">{shown.length}</span> of {items.length} exceptions</span>
        </div>
        <div className="px-2 pb-3 pt-2">
          <Table head={['Ref', 'Document', 'Type', 'Rule', 'Reason', 'Row', 'Status', 'Action']}>
            {shown.map((e) => (
              <tr key={e.key} className="hover:bg-surface-2/60">
                <Td className="whitespace-nowrap text-muted">{e.key}</Td>
                <Td className="font-semibold">{e.id}</Td>
                <Td><TypeBadge type={e.type} /></Td>
                <Td className="whitespace-nowrap">{e.rule}</Td>
                <Td className="min-w-[280px] text-ink-2">{e.reason}</Td>
                <Td className="text-muted">{e.row ?? '–'}</Td>
                <Td>
                  <StatusPill status={e.status} />
                  {e.resolved_at && <p className="mt-0.5 text-[11px] text-muted">{fmtDateTime(e.resolved_at)}</p>}
                </Td>
                <Td>
                  <button disabled={busy === e.key} onClick={() => toggle(e)}
                    className={`flex items-center gap-1 whitespace-nowrap rounded-lg border px-2.5 py-1 text-xs font-medium transition disabled:opacity-50 ${
                      e.status === 'Open' ? 'border-brand/40 text-brand hover:bg-brand-soft' : 'border-line text-ink-2 hover:text-ink'}`}>
                    {e.status === 'Open' ? <><CircleCheck size={13} /> Resolve</> : <><Undo2 size={13} /> Re-open</>}
                  </button>
                </Td>
              </tr>
            ))}
          </Table>
          {shown.length === 0 && <Empty text="No exceptions match these filters." />}
        </div>
      </Card>
    </div>
  )
}
