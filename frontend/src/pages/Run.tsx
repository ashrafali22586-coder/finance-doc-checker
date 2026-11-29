import { CircleAlert, CircleCheck, CloudUpload, FileSpreadsheet, LoaderCircle, Play, RotateCcw, X } from 'lucide-react'
import { useRef, useState } from 'react'
import { api, pct, type Summary } from '../api'
import { Card, CardHeader } from '../components/ui'
import { useRefresh } from '../hooks'

const FILES: [string, string][] = [
  ['invoices.csv', 'invoice_no, vendor_id, po_no, qty, amount, invoice_date, received_at, processed_at'],
  ['purchase_orders.csv', 'po_no, vendor_id, item, qty, unit_price'],
  ['goods_receipts.csv', 'grn_no, po_no, qty_received, date'],
  ['vendors.csv', 'vendor_id, vendor_name'],
  ['loans.csv', 'loan_id, borrower, amount, interest_rate, tenure_months, kyc_id, documents_received, received_at, processed_at'],
  ['mortgages.csv', 'app_id, applicant, monthly_income, loan_amount, property_value, interest_rate, tenure_months, documents_received, received_at, processed_at'],
]

export default function Run({ go }: { go: (r: string) => void }) {
  const { bump } = useRefresh()
  const [files, setFiles] = useState<File[]>([])
  const [slaHours, setSlaHours] = useState(24)
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)
  const input = useRef<HTMLInputElement>(null)

  const add = (list: FileList | null) => {
    if (!list) return
    const next = [...files]
    for (const f of Array.from(list)) {
      const i = next.findIndex((x) => x.name === f.name)
      if (i >= 0) next[i] = f; else next.push(f)
    }
    setFiles(next)
  }

  const run = async (kind: 'upload' | 'reset') => {
    setBusy(true); setError(null); setResult(null)
    try {
      const s = kind === 'upload' ? await api.analyze(files, slaHours) : await api.reset(slaHours)
      setResult(s); bump()
      if (kind === 'reset') setFiles([])
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
      <div className="space-y-4 xl:col-span-3">
        <Card className="p-5">
          <div onDragOver={(e) => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); add(e.dataTransfer.files) }}
            onClick={() => input.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-12 text-center transition ${
              drag ? 'border-brand bg-brand-soft' : 'border-line hover:border-brand/60 hover:bg-surface-2'}`}>
            <span className="grid size-14 place-items-center rounded-2xl bg-brand-soft text-brand"><CloudUpload size={28} /></span>
            <p className="mt-4 text-base font-semibold text-ink">Drop CSV files here or click to browse</p>
            <p className="mt-1 text-[13px] text-ink-2">Name each file like the sample (e.g. <code>invoices.csv</code>). Files you leave out use the sample data.</p>
            <input ref={input} type="file" accept=".csv" multiple hidden onChange={(e) => add(e.target.files)} />
          </div>

          {files.length > 0 && (
            <ul className="mt-4 space-y-2">
              {files.map((f) => (
                <li key={f.name} className="flex items-center justify-between rounded-xl border border-line bg-surface-2 px-3 py-2 text-[13px]">
                  <span className="flex items-center gap-2 text-ink"><FileSpreadsheet size={15} className="text-good-text" /> {f.name}
                    <span className="text-muted">{(f.size / 1024).toFixed(1)} KB</span></span>
                  <button onClick={() => setFiles(files.filter((x) => x !== f))} aria-label={`Remove ${f.name}`}><X size={15} className="text-muted hover:text-ink" /></button>
                </li>
              ))}
            </ul>
          )}

          <div className="mt-5 flex flex-wrap items-end gap-3">
            <label className="text-[13px] text-ink-2">
              SLA target (hours)
              <input type="number" min={1} value={slaHours} onChange={(e) => setSlaHours(Number(e.target.value) || 24)}
                className="mt-1 block w-28 rounded-xl border border-line bg-surface-2 px-3 py-2 text-ink outline-none focus:border-brand" />
            </label>
            <button disabled={busy || !files.length} onClick={() => run('upload')}
              className="flex items-center gap-2 rounded-xl bg-brand px-4 py-2.5 text-sm font-semibold text-white shadow-card hover:brightness-110 disabled:opacity-40">
              {busy ? <LoaderCircle size={16} className="animate-spin" /> : <Play size={16} />} Run checks
            </button>
            <button disabled={busy} onClick={() => run('reset')}
              className="flex items-center gap-2 rounded-xl border border-line bg-surface px-4 py-2.5 text-sm font-medium text-ink-2 hover:text-ink disabled:opacity-40">
              <RotateCcw size={16} /> Use sample data
            </button>
          </div>
        </Card>

        {error && (
          <Card className="flex items-start gap-3 border-critical/40 p-4 text-[13px]">
            <CircleAlert size={18} className="mt-0.5 shrink-0 text-critical-text" />
            <div><p className="font-semibold text-critical-text">Could not run the checks</p><p className="mt-0.5 text-ink-2">{error}</p></div>
          </Card>
        )}
        {result && (
          <Card className="flex flex-wrap items-center gap-4 p-4 text-[13px]">
            <CircleCheck size={20} className="text-good-text" />
            <div className="flex-1">
              <p className="font-semibold text-ink">Checks complete · {result.source}</p>
              <p className="text-ink-2">{result.kpis.processed} documents · accuracy {pct(result.kpis.accuracy)} ·
                {' '}{result.kpis.exceptions} exceptions · {pct(result.kpis.sla_pct)} within {result.sla_hours}h SLA</p>
            </div>
            <button onClick={() => go('dashboard')} className="rounded-lg border border-line px-3 py-1.5 font-medium text-brand hover:bg-brand-soft">Open dashboard</button>
          </Card>
        )}
      </div>

      <Card className="xl:col-span-2">
        <CardHeader title="Expected files" subtitle="Required columns for each CSV" icon={FileSpreadsheet} />
        <ul className="space-y-3 px-5 pb-5 pt-4">
          {FILES.map(([name, cols]) => (
            <li key={name} className="rounded-xl border border-line bg-surface-2 p-3">
              <p className="flex items-center justify-between text-[13px] font-semibold text-ink">
                {name}
                {files.some((f) => f.name === name) && <span className="text-xs font-medium text-good-text">added</span>}
              </p>
              <p className="mt-1 font-mono text-[11px] leading-relaxed text-ink-2">{cols}</p>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  )
}
