import { Calculator, CircleCheck, CircleX, Gauge, IndianRupee, Percent } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api, inr, pct, type EmiResult } from '../api'
import { Card, CardHeader, Meter } from '../components/ui'

const FIELDS: { key: string; label: string; suffix: string; step: number }[] = [
  { key: 'principal', label: 'Loan amount', suffix: '₹', step: 50000 },
  { key: 'annual_rate', label: 'Interest rate (yearly)', suffix: '%', step: 0.05 },
  { key: 'months', label: 'Tenure', suffix: 'months', step: 12 },
  { key: 'property_value', label: 'Property value', suffix: '₹', step: 50000 },
  { key: 'monthly_income', label: 'Monthly income', suffix: '₹', step: 5000 },
]

export default function CalculatorPage() {
  const [form, setForm] = useState<Record<string, number>>({
    principal: 4560000, annual_rate: 8.9, months: 300, property_value: 5300000, monthly_income: 127000,
  })
  const [res, setRes] = useState<EmiResult | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const t = setTimeout(() => {
      api.emi(form).then((r) => { setRes(r); setError(null) }).catch((e: Error) => setError(e.message))
    }, 200)
    return () => clearTimeout(t)
  }, [form])

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
      <Card className="xl:col-span-2">
        <CardHeader title="Application details" subtitle="Prefilled with M4003 from the sample data" icon={Calculator} />
        <div className="space-y-4 px-5 pb-5 pt-4">
          {FIELDS.map((f) => (
            <label key={f.key} className="block text-[13px] text-ink-2">
              {f.label}
              <div className="mt-1 flex items-center rounded-xl border border-line bg-surface-2 px-3 focus-within:border-brand">
                <input type="number" step={f.step} min={0} value={form[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: Number(e.target.value) })}
                  className="tabular w-full bg-transparent py-2 text-[15px] text-ink outline-none" />
                <span className="text-muted">{f.suffix}</span>
              </div>
            </label>
          ))}
          {error && <p className="text-[13px] text-critical-text">{error}</p>}
        </div>
      </Card>

      <div className="space-y-4 xl:col-span-3">
        {res && (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <Result icon={IndianRupee} label="Monthly EMI" value={inr(res.emi)} />
              <Result icon={Percent} label="Total interest" value={inr(res.total_interest)} />
              <Result icon={IndianRupee} label="Total payable" value={inr(res.total_payable)} />
            </div>
            <Check title="Loan-to-value (LTV)" value={res.ltv} limit={0.8}
              explain="Loan ÷ property value. Above 80% the borrower's stake is too small to protect the lender if prices fall." />
            <Check title="EMI-to-income" value={res.emi_to_income} limit={0.5}
              explain="Monthly EMI ÷ monthly income. Above 50% the borrower is likely to struggle with repayments." />
          </>
        )}
      </div>
    </div>
  )
}

function Result({ icon: Icon, label, value }: { icon: typeof Gauge; label: string; value: string }) {
  return (
    <Card className="p-5">
      <p className="flex items-center gap-2 text-[13px] font-medium text-ink-2"><Icon size={15} className="text-brand" /> {label}</p>
      <p className="mt-2 text-2xl font-semibold tracking-tight text-ink">{value}</p>
    </Card>
  )
}

function Check({ title, value, limit, explain }: { title: string; value: number | null; limit: number; explain: string }) {
  if (value === null) return null
  const ok = value <= limit
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <p className="flex items-center gap-2 font-semibold text-ink"><Gauge size={17} className="text-brand" /> {title}</p>
        <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-semibold ${
          ok ? 'bg-good-soft text-good-text' : 'bg-critical-soft text-critical-text'}`}>
          {ok ? <CircleCheck size={13} /> : <CircleX size={13} />} {ok ? 'Within limit' : 'Exception'}
        </span>
      </div>
      <div className="mt-4 flex items-end gap-3">
        <p className="text-[32px] font-semibold leading-none text-ink">{pct(value)}</p>
        <p className="pb-1 text-[13px] text-ink-2">limit {pct(limit, 0)}</p>
      </div>
      <div className="mt-4"><Meter value={value} limit={limit} /></div>
      <p className="mt-3 text-[13px] text-ink-2">{explain}</p>
    </Card>
  )
}
