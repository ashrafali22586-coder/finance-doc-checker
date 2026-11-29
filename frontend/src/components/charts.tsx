import { CircleCheck, CircleX } from 'lucide-react'
import {
  Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { pct, type SlaData, type Summary } from '../api'
import { ChartTooltip, Legend, Table, Td } from './ui'

// Status colours (good / critical) are used only where colour means pass / fail,
// always with an icon + label in the legend. Identity bars use series slot 1.
const C = { series: 'var(--series-1)', good: 'var(--good)', critical: 'var(--critical)', surface: 'var(--surface-1)' }
const tick = { fill: 'var(--muted)', fontSize: 12 }
// ?static in the URL turns chart animation off (used for screenshots)
const animate = !new URLSearchParams(location.search).has('static')

export const passFailLegend = (
  <Legend items={[
    { label: 'Passed every rule', color: C.good, icon: CircleCheck },
    { label: 'Failed one or more', color: C.critical, icon: CircleX },
  ]} />
)

export function PassFailByType({ summary }: { summary: Summary }) {
  const data = summary.by_type.filter((r) => r.type !== 'Total')
  return (
    <ResponsiveContainer width="100%" height={200}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 56, top: 4, bottom: 0 }} barSize={22}>
        <CartesianGrid horizontal={false} />
        <XAxis type="number" tick={tick} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="type" tick={{ ...tick, fill: 'var(--ink-2)' }} axisLine={false} tickLine={false} width={72} />
        <Tooltip cursor={{ fill: 'var(--surface-2)' }} content={({ active, payload }) => {
          if (!active || !payload?.length) return null
          const r = payload[0].payload as (typeof data)[number]
          return <ChartTooltip title={r.type} rows={[['Processed', String(r.processed)], ['Passed', String(r.passed)],
            ['Failed', String(r.failed)], ['Accuracy', pct(r.accuracy)]]} />
        }} />
        <Bar isAnimationActive={animate} dataKey="passed" stackId="a" fill={C.good} stroke={C.surface} strokeWidth={2} radius={[4, 0, 0, 4]} />
        <Bar isAnimationActive={animate} dataKey="failed" stackId="a" fill={C.critical} stroke={C.surface} strokeWidth={2} radius={[0, 4, 4, 0]}>
          <LabelList dataKey="accuracy" position="right" formatter={(v) => pct(Number(v), 0)}
            style={{ fill: 'var(--ink-2)', fontSize: 12, fontWeight: 600 }} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export function PassFailTable({ summary }: { summary: Summary }) {
  return (
    <Table head={['Type', 'Processed', 'Passed', 'Failed', 'Accuracy']} dense>
      {summary.by_type.map((r) => (
        <tr key={r.type} className={r.type === 'Total' ? 'font-semibold' : ''}>
          <Td>{r.type}</Td><Td>{r.processed}</Td><Td>{r.passed}</Td><Td>{r.failed}</Td><Td>{pct(r.accuracy)}</Td>
        </tr>
      ))}
    </Table>
  )
}

export function ExceptionsByRule({ summary }: { summary: Summary }) {
  const data = summary.by_rule.map((r) => ({ ...r, label: `${r.rule} · ${r.type}` }))
  return (
    <ResponsiveContainer width="100%" height={Math.max(180, data.length * 30)}>
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 32, top: 4, bottom: 0 }} barSize={14}>
        <CartesianGrid horizontal={false} />
        <XAxis type="number" allowDecimals={false} tick={tick} axisLine={false} tickLine={false} />
        <YAxis type="category" dataKey="label" tick={{ ...tick, fill: 'var(--ink-2)' }} axisLine={false} tickLine={false} width={240} />
        <Tooltip cursor={{ fill: 'var(--surface-2)' }} content={({ active, payload }) => {
          if (!active || !payload?.length) return null
          const r = payload[0].payload as (typeof data)[number]
          return <ChartTooltip title={r.rule} rows={[['Document type', r.type], ['Exceptions', String(r.count)]]} />
        }} />
        <Bar isAnimationActive={animate} dataKey="count" fill={C.series} radius={[0, 4, 4, 0]}>
          <LabelList dataKey="count" position="right" style={{ fill: 'var(--ink-2)', fontSize: 12, fontWeight: 600 }} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export function ExceptionsByRuleTable({ summary }: { summary: Summary }) {
  return (
    <Table head={['Rule', 'Type', 'Exceptions']} dense>
      {summary.by_rule.map((r) => (
        <tr key={r.type + r.rule}><Td>{r.rule}</Td><Td>{r.type}</Td><Td>{r.count}</Td></tr>
      ))}
    </Table>
  )
}

export const turnaroundLegend = (slaHours: number) => (
  <Legend items={[
    { label: `Within ${slaHours}h SLA`, color: C.series, icon: CircleCheck },
    { label: 'SLA breached', color: C.critical, icon: CircleX },
  ]} />
)

export function TurnaroundHistogram({ sla, height = 220 }: { sla: SlaData; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={sla.histogram} margin={{ left: -16, right: 8, top: 16, bottom: 0 }} barCategoryGap={6}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="bucket" tick={tick} axisLine={false} tickLine={false} interval={0} />
        <YAxis allowDecimals={false} tick={tick} axisLine={false} tickLine={false} />
        <Tooltip cursor={{ fill: 'var(--surface-2)' }} content={({ active, payload }) => {
          if (!active || !payload?.length) return null
          const b = payload[0].payload as SlaData['histogram'][number]
          return <ChartTooltip title={`Processed in ${b.bucket}`} rows={[['Items', String(b.count)],
            ['SLA', b.breach ? 'Breached' : 'Within target']]} />
        }} />
        <Bar isAnimationActive={animate} dataKey="count" radius={[4, 4, 0, 0]}>
          {sla.histogram.map((b) => <Cell key={b.bucket} fill={b.breach ? C.critical : C.series} />)}
          <LabelList dataKey="count" position="top" formatter={(v) => (Number(v) ? String(v) : '')}
            style={{ fill: 'var(--ink-2)', fontSize: 11, fontWeight: 600 }} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export function TurnaroundTable({ sla }: { sla: SlaData }) {
  return (
    <Table head={['Turnaround', 'Items', 'SLA']} dense>
      {sla.histogram.map((b) => (
        <tr key={b.bucket}><Td>{b.bucket}</Td><Td>{b.count}</Td><Td>{b.breach ? 'Breached' : 'Within target'}</Td></tr>
      ))}
    </Table>
  )
}
