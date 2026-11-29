import { Clock, Hourglass, Timer } from 'lucide-react'
import { useState } from 'react'
import { api, fmtDateTime, pct, type ItemType } from '../api'
import { TurnaroundHistogram, TurnaroundTable, turnaroundLegend } from '../components/charts'
import { Card, CardHeader, ChartCard, Segmented, StatTile, StatusPill, Table, Td, TYPE_ICON, TypeBadge } from '../components/ui'
import { useApi, useRefresh } from '../hooks'

export default function Sla() {
  const { version } = useRefresh()
  const sla = useApi(api.sla, [version]).data
  const summary = useApi(api.summary, [version]).data
  const [view, setView] = useState<'breached' | 'all'>('breached')
  if (!sla || !summary) return null

  const items = [...sla.items].sort((a, b) => b.hours_taken - a.hours_taken)
  const shown = view === 'breached' ? items.filter((s) => !s.within_sla) : items
  const maxHours = Math.max(...items.map((s) => s.hours_taken), sla.sla_hours)

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {summary.by_type.map((t) => (
          <StatTile key={t.type} label={t.type === 'Total' ? 'All documents' : `${t.type}s`} value={pct(t.sla_pct)}
            icon={t.type === 'Total' ? Timer : TYPE_ICON[t.type as ItemType]}
            tone={t.sla_pct >= 0.9 ? 'good' : 'critical'}
            hint={<>{t.processed - t.within_sla} breached · avg {t.avg_hours}h</>} />
        ))}
      </div>

      <ChartCard title="Turnaround distribution" subtitle={`All ${sla.count} items · SLA target ${sla.sla_hours} hours`}
        icon={Hourglass} legend={turnaroundLegend(sla.sla_hours)}
        chart={<TurnaroundHistogram sla={sla} height={260} />} table={<TurnaroundTable sla={sla} />} />

      <Card>
        <CardHeader title={view === 'breached' ? 'SLA breaches' : 'All items'} subtitle="Slowest first"
          icon={Clock} action={
            <Segmented value={view} onChange={setView} options={[
              { value: 'breached', label: `Breached · ${items.filter((s) => !s.within_sla).length}` },
              { value: 'all', label: `All · ${items.length}` }]} />} />
        <div className="px-2 pb-3 pt-3">
          <Table head={['Document', 'Type', 'Received', 'Processed', 'Hours taken', 'SLA']}>
            {shown.map((s) => (
              <tr key={s.type + s.id + s.received_at} className="hover:bg-surface-2/60">
                <Td className="font-semibold">{s.id}</Td>
                <Td><TypeBadge type={s.type} /></Td>
                <Td className="whitespace-nowrap text-ink-2">{fmtDateTime(s.received_at)}</Td>
                <Td className="whitespace-nowrap text-ink-2">{fmtDateTime(s.processed_at)}</Td>
                <Td className="w-[30%]">
                  <div className="flex items-center gap-3">
                    <div className="relative h-1.5 flex-1 rounded-full bg-surface-2">
                      <div className={`h-full rounded-full ${s.within_sla ? 'bg-brand' : 'bg-critical'}`}
                        style={{ width: `${(s.hours_taken / maxHours) * 100}%` }} />
                      <div className="absolute -top-1 h-3.5 w-0.5 rounded bg-ink-2" style={{ left: `${(sla.sla_hours / maxHours) * 100}%` }}
                        title={`${sla.sla_hours}h target`} />
                    </div>
                    <span className="w-12 text-right font-medium">{s.hours_taken}h</span>
                  </div>
                </Td>
                <Td><StatusPill status={s.within_sla ? 'On time' : 'Breached'} /></Td>
              </tr>
            ))}
          </Table>
        </div>
      </Card>
    </div>
  )
}
