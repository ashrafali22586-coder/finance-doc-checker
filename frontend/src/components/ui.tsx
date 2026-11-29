import { CircleCheck, CircleX, Clock, Landmark, House, Receipt, Table2, ChartColumn, type LucideIcon } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import type { ItemType } from '../api'

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-line bg-surface shadow-card ${className}`}>{children}</section>
  )
}

export function CardHeader({ title, subtitle, icon: Icon, action }: {
  title: string; subtitle?: string; icon?: LucideIcon; action?: ReactNode
}) {
  return (
    <header className="flex items-start justify-between gap-4 px-5 pt-5">
      <div className="flex items-start gap-3">
        {Icon && (
          <span className="mt-0.5 grid size-8 place-items-center rounded-lg bg-brand-soft text-brand">
            <Icon size={16} strokeWidth={2.2} />
          </span>
        )}
        <div>
          <h2 className="text-[15px] font-semibold text-ink">{title}</h2>
          {subtitle && <p className="mt-0.5 text-[13px] text-ink-2">{subtitle}</p>}
        </div>
      </div>
      {action}
    </header>
  )
}

/** A chart card with a Chart / Table switch, so every chart also has a table view. */
export function ChartCard({ title, subtitle, icon, chart, table, legend }: {
  title: string; subtitle?: string; icon?: LucideIcon; chart: ReactNode; table: ReactNode; legend?: ReactNode
}) {
  const [view, setView] = useState<'chart' | 'table'>('chart')
  const toggle = (
    <div className="flex rounded-lg border border-line bg-surface-2 p-0.5" role="tablist" aria-label={`${title} view`}>
      {([['chart', ChartColumn, 'Chart'], ['table', Table2, 'Table']] as const).map(([key, Icon, label]) => (
        <button key={key} role="tab" aria-selected={view === key} onClick={() => setView(key)}
          className={`flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium transition ${
            view === key ? 'bg-surface text-ink shadow-card' : 'text-muted hover:text-ink'}`}>
          <Icon size={13} /> {label}
        </button>
      ))}
    </div>
  )
  return (
    <Card>
      <CardHeader title={title} subtitle={subtitle} icon={icon} action={toggle} />
      {legend && view === 'chart' && <div className="px-5 pt-3">{legend}</div>}
      <div className="px-3 pb-4 pt-2">{view === 'chart' ? chart : <div className="px-2">{table}</div>}</div>
    </Card>
  )
}

export function Legend({ items }: { items: { label: string; color: string; icon?: LucideIcon }[] }) {
  return (
    <ul className="flex flex-wrap gap-4 text-xs text-ink-2">
      {items.map(({ label, color, icon: Icon }) => (
        <li key={label} className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-sm" style={{ background: color }} />
          {Icon && <Icon size={12} className="text-muted" />}
          {label}
        </li>
      ))}
    </ul>
  )
}

export function StatTile({ label, value, hint, icon: Icon, tone = 'brand' }: {
  label: string; value: string; hint?: ReactNode; icon: LucideIcon; tone?: 'brand' | 'good' | 'warning' | 'critical'
}) {
  const accent = { brand: 'bg-brand', good: 'bg-good', warning: 'bg-warning', critical: 'bg-critical' }[tone]
  const toneClass = {
    brand: 'bg-brand-soft text-brand',
    good: 'bg-good-soft text-good-text',
    warning: 'bg-warning-soft text-warning-text',
    critical: 'bg-critical-soft text-critical-text',
  }[tone]
  return (
    <Card className="relative overflow-hidden p-5">
      <span className={`absolute inset-x-0 top-0 h-1 ${accent}`} aria-hidden />
      <div className="flex items-center justify-between">
        <p className="text-[13px] font-medium text-ink-2">{label}</p>
        <span className={`grid size-9 place-items-center rounded-xl ${toneClass}`}><Icon size={18} strokeWidth={2.2} /></span>
      </div>
      <p className="mt-3 text-[32px] font-semibold leading-none tracking-tight text-ink">{value}</p>
      {hint && <p className="mt-2 text-[13px] text-ink-2">{hint}</p>}
    </Card>
  )
}

export function StatusPill({ status }: { status: string }) {
  const map: Record<string, [string, LucideIcon]> = {
    Passed: ['bg-good-soft text-good-text', CircleCheck],
    Resolved: ['bg-good-soft text-good-text', CircleCheck],
    Failed: ['bg-critical-soft text-critical-text', CircleX],
    Open: ['bg-warning-soft text-warning-text', Clock],
    Breached: ['bg-critical-soft text-critical-text', CircleX],
    'On time': ['bg-good-soft text-good-text', CircleCheck],
  }
  const [cls, Icon] = map[status] ?? ['bg-surface-2 text-ink-2', Clock]
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}>
      <Icon size={12} strokeWidth={2.4} /> {status}
    </span>
  )
}

export const TYPE_ICON: Record<ItemType, LucideIcon> = { Invoice: Receipt, Loan: Landmark, Mortgage: House }

/** Identity colour per document type (categorical slots: blue, aqua, violet). */
export const TYPE_STYLE: Record<ItemType, { soft: string; text: string; bar: string }> = {
  Invoice: { soft: 'bg-invoice-soft', text: 'text-invoice', bar: 'bg-invoice' },
  Loan: { soft: 'bg-loan-soft', text: 'text-loan', bar: 'bg-loan' },
  Mortgage: { soft: 'bg-mortgage-soft', text: 'text-mortgage-text', bar: 'bg-mortgage' },
}

export function TypeBadge({ type }: { type: ItemType }) {
  const Icon = TYPE_ICON[type]
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium text-ink ${TYPE_STYLE[type].soft}`}>
      <Icon size={12} className={TYPE_STYLE[type].text} /> {type}
    </span>
  )
}

/** Horizontal meter: a value against a limit marker. */
export function Meter({ value, limit, max = 1, good = 'below', barClass = 'bg-brand' }: {
  value: number; limit?: number; max?: number; good?: 'below' | 'above'; barClass?: string
}) {
  const ok = limit === undefined ? true : good === 'below' ? value <= limit : value >= limit
  const width = Math.min(value / max, 1) * 100
  return (
    <div className="relative h-1.5 w-full rounded-full bg-surface-2">
      <div className={`h-full rounded-full ${ok ? barClass : 'bg-critical'}`} style={{ width: `${width}%` }} />
      {limit !== undefined && (
        <div className="absolute -top-1 h-3.5 w-0.5 rounded bg-ink-2" style={{ left: `${(limit / max) * 100}%` }}
          title={`Limit ${(limit * 100).toFixed(0)}%`} />
      )}
    </div>
  )
}

export function Table({ head, children, dense = false }: { head: ReactNode[]; children: ReactNode; dense?: boolean }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-[13px]">
        <thead>
          <tr className="border-b border-line text-xs uppercase tracking-wide text-muted">
            {head.map((h, i) => <th key={i} className={`whitespace-nowrap px-3 font-medium ${dense ? 'py-2' : 'py-2.5'}`}>{h}</th>)}
          </tr>
        </thead>
        <tbody className="tabular divide-y divide-[var(--border)]">{children}</tbody>
      </table>
    </div>
  )
}

export function Td({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <td className={`px-3 py-2.5 align-middle text-ink ${className}`}>{children}</td>
}

export function Segmented<T extends string>({ value, options, onChange }: {
  value: T; options: { value: T; label: string; icon?: LucideIcon }[]; onChange: (v: T) => void
}) {
  return (
    <div className="inline-flex max-w-full overflow-x-auto rounded-xl border border-line bg-surface-2 p-1">
      {options.map(({ value: v, label, icon: Icon }) => (
        <button key={v} onClick={() => onChange(v)} aria-pressed={value === v}
          className={`flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-[13px] font-medium transition ${
            value === v ? 'bg-surface text-ink shadow-card' : 'text-ink-2 hover:text-ink'}`}>
          {Icon && <Icon size={14} />} {label}
        </button>
      ))}
    </div>
  )
}

export function ChartTooltip({ title, rows }: { title: string; rows: [string, string][] }) {
  return (
    <div className="rounded-lg border border-line bg-surface px-3 py-2 text-xs shadow-card">
      <p className="mb-1 font-semibold text-ink">{title}</p>
      {rows.map(([k, v]) => (
        <p key={k} className="flex justify-between gap-4 text-ink-2"><span>{k}</span><span className="tabular text-ink">{v}</span></p>
      ))}
    </div>
  )
}

export function Empty({ text }: { text: string }) {
  return <p className="px-5 py-10 text-center text-sm text-muted">{text}</p>
}
