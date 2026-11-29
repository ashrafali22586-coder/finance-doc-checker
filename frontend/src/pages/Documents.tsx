import { House, Landmark, Receipt } from 'lucide-react'
import { useState } from 'react'
import { api, inr, pct, type DocRow } from '../api'
import { Card, Meter, Segmented, StatusPill, Table, Td } from '../components/ui'
import { useApi, useRefresh } from '../hooks'

type Kind = 'invoices' | 'loans' | 'mortgages'

const s = (v: unknown) => (v === null || v === undefined || v === '' ? '–' : String(v))
const n = (v: unknown) => Number(v ?? 0)
const date = (v: unknown) => (v ? new Date(String(v)).toLocaleDateString('en-IN', { day: '2-digit', month: 'short' }) : '–')

function Rules({ row }: { row: DocRow }) {
  if (!row.rules_failed.length) return <span className="text-muted">–</span>
  return (
    <div className="flex flex-wrap gap-1">
      {row.rules_failed.map((r) => (
        <span key={r} className="rounded-md bg-critical-soft px-1.5 py-0.5 text-[11px] font-medium text-critical-text">{r}</span>
      ))}
    </div>
  )
}

function Docs({ list }: { list: unknown }) {
  const docs = (list as string[]) ?? []
  return <span className="text-ink-2" title={docs.join(', ')}>{docs.length} received</span>
}

export default function Documents() {
  const { version } = useRefresh()
  const [kind, setKind] = useState<Kind>(() => {
    const tab = new URLSearchParams(location.search).get('tab')
    return tab === 'loans' || tab === 'mortgages' ? tab : 'invoices'
  })
  const { data } = useApi(() => api.documents(kind), [kind, version])
  const rows = data?.items ?? []
  const failed = rows.filter((r) => r.status === 'Failed').length

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Segmented<Kind> value={kind} onChange={setKind} options={[
          { value: 'invoices', label: 'Invoices', icon: Receipt },
          { value: 'loans', label: 'Loans', icon: Landmark },
          { value: 'mortgages', label: 'Mortgages', icon: House }]} />
        <p className="text-[13px] text-ink-2">
          <span className="font-semibold text-ink">{rows.length}</span> documents ·{' '}
          <span className="font-semibold text-critical-text">{failed}</span> failed
        </p>
      </div>

      <Card className="px-2 py-3">
        {kind === 'invoices' && (
          <Table head={['Row', 'Invoice', 'Vendor', 'PO', 'Qty', 'Amount', 'Invoice date', 'Status', 'Failed rules']}>
            {rows.map((r) => (
              <tr key={r.row} className="hover:bg-surface-2/60">
                <Td className="text-muted">{r.row}</Td>
                <Td className="font-semibold">{s(r.invoice_no)}</Td>
                <Td><p>{s(r.vendor_name)}</p><p className="text-xs text-muted">{s(r.vendor_id)}</p></Td>
                <Td>{s(r.po_no)}</Td>
                <Td>{s(r.qty)}</Td>
                <Td className="font-medium">{inr(n(r.amount))}</Td>
                <Td className="text-ink-2">{date(r.invoice_date)}</Td>
                <Td><StatusPill status={r.status} /></Td>
                <Td><Rules row={r} /></Td>
              </tr>
            ))}
          </Table>
        )}

        {kind === 'loans' && (
          <Table head={['Row', 'Loan', 'Borrower', 'Amount', 'Rate', 'Tenure', 'EMI', 'KYC id', 'Documents', 'Status', 'Failed rules']}>
            {rows.map((r) => (
              <tr key={r.row} className="hover:bg-surface-2/60">
                <Td className="text-muted">{r.row}</Td>
                <Td className="font-semibold">{s(r.loan_id)}</Td>
                <Td>{s(r.borrower)}</Td>
                <Td className="font-medium">{inr(n(r.amount))}</Td>
                <Td className={n(r.interest_rate) < 7 || n(r.interest_rate) > 18 ? 'font-semibold text-critical-text' : ''}>{n(r.interest_rate)}%</Td>
                <Td>{s(r.tenure_months)} mo</Td>
                <Td>{inr(n(r.emi))}</Td>
                <Td className="font-mono text-xs">{s(r.kyc_id)}</Td>
                <Td><Docs list={r.documents_received} /></Td>
                <Td><StatusPill status={r.status} /></Td>
                <Td><Rules row={r} /></Td>
              </tr>
            ))}
          </Table>
        )}

        {kind === 'mortgages' && (
          <Table head={['Row', 'Application', 'Applicant', 'Loan', 'Property value', 'LTV (limit 80%)', 'EMI / income (limit 50%)', 'Documents', 'Status', 'Failed rules']}>
            {rows.map((r) => (
              <tr key={r.row} className="hover:bg-surface-2/60">
                <Td className="text-muted">{r.row}</Td>
                <Td className="font-semibold">{s(r.app_id)}</Td>
                <Td>{s(r.applicant)}</Td>
                <Td className="font-medium">{inr(n(r.loan_amount))}</Td>
                <Td>{inr(n(r.property_value))}</Td>
                <Td className="min-w-[150px]">
                  <div className="mb-1 flex justify-between text-xs"><span className={n(r.ltv) > 0.8 ? 'font-semibold text-critical-text' : ''}>{pct(n(r.ltv))}</span></div>
                  <Meter value={n(r.ltv)} limit={0.8} />
                </Td>
                <Td className="min-w-[170px]">
                  <div className="mb-1 flex justify-between text-xs">
                    <span className={n(r.emi_to_income) > 0.5 ? 'font-semibold text-critical-text' : ''}>{pct(n(r.emi_to_income))}</span>
                    <span className="text-muted">EMI {inr(n(r.emi))}</span>
                  </div>
                  <Meter value={n(r.emi_to_income)} limit={0.5} />
                </Td>
                <Td><Docs list={r.documents_received} /></Td>
                <Td><StatusPill status={r.status} /></Td>
                <Td><Rules row={r} /></Td>
              </tr>
            ))}
          </Table>
        )}
      </Card>
    </div>
  )
}
