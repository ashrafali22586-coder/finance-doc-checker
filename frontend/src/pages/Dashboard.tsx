import { ArrowRight, ChartBar, FileStack, ListChecks, Target, Timer, TriangleAlert } from 'lucide-react'
import { api, pct, type ExceptionItem, type ItemType } from '../api'
import {
  ExceptionsByRule, ExceptionsByRuleTable, PassFailByType, PassFailTable, passFailLegend,
  TurnaroundHistogram, TurnaroundTable, turnaroundLegend,
} from '../components/charts'
import Hero from '../components/Hero'
import { Card, CardHeader, ChartCard, Meter, StatTile, StatusPill, Table, Td, TYPE_ICON, TYPE_STYLE, TypeBadge } from '../components/ui'
import { useApi, useRefresh } from '../hooks'

export default function Dashboard({ go }: { go: (r: string) => void }) {
  const { version, bump } = useRefresh()
  const summary = useApi(api.summary, [version]).data
  const sla = useApi(api.sla, [version]).data
  const exceptions = useApi(api.exceptions, [version]).data

  if (!summary || !sla || !exceptions) return <Skeleton />
  const k = summary.kpis
  const openItems = exceptions.items.filter((e) => e.status === 'Open').slice(0, 6)

  const resolve = async (e: ExceptionItem) => { await api.setStatus(e.key, 'Resolved'); bump() }

  return (
    <div className="space-y-6">
      <Hero summary={summary} go={go} />

      {/* KPI tiles */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile label="Documents processed" value={String(k.processed)} icon={FileStack}
          hint={<>{summary.by_type.filter((t) => t.type !== 'Total').map((t) => `${t.processed} ${t.type.toLowerCase()}s`).join(' · ')}</>} />
        <StatTile label="Accuracy" value={pct(k.accuracy)} icon={Target} tone="good"
          hint={<>{k.passed} passed every rule, {k.failed} failed</>} />
        <StatTile label="Open exceptions" value={String(k.open_exceptions)} icon={TriangleAlert}
          tone={k.open_exceptions ? 'warning' : 'good'}
          hint={<>{k.exceptions} found · {k.resolved_exceptions} resolved</>} />
        <StatTile label={`Within ${summary.sla_hours}h SLA`} value={pct(k.sla_pct)} icon={Timer}
          tone={k.sla_pct >= 0.9 ? 'good' : 'critical'}
          hint={<>{k.sla_breaches} breaches · avg {k.avg_hours}h turnaround</>} />
      </div>

      {/* Per-type cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {summary.by_type.filter((t) => t.type !== 'Total').map((t) => {
          const Icon = TYPE_ICON[t.type as ItemType]
          const style = TYPE_STYLE[t.type as ItemType]
          return (
            <Card key={t.type} className="p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <span className={`grid size-10 place-items-center rounded-xl ${style.soft} ${style.text}`}><Icon size={19} /></span>
                  <div>
                    <p className="font-semibold text-ink">{t.type === 'Invoice' ? 'Invoice to Pay' : t.type === 'Loan' ? 'Loans' : 'Mortgage origination'}</p>
                    <p className="text-xs text-ink-2">{t.processed} documents · {t.exceptions} exceptions</p>
                  </div>
                </div>
                <p className="text-2xl font-semibold text-ink">{pct(t.accuracy, 0)}</p>
              </div>
              <div className="mt-4 space-y-3 text-xs text-ink-2">
                <div>
                  <div className="mb-1.5 flex justify-between"><span>Accuracy</span><span className="tabular text-ink">{t.passed}/{t.processed}</span></div>
                  <Meter value={t.accuracy} barClass={style.bar} />
                </div>
                <div>
                  <div className="mb-1.5 flex justify-between"><span>Within SLA</span><span className="tabular text-ink">{pct(t.sla_pct, 0)} · avg {t.avg_hours}h</span></div>
                  <Meter value={t.sla_pct} limit={0.9} good="above" barClass={style.bar} />
                </div>
              </div>
            </Card>
          )
        })}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <ChartCard title="Pass vs fail by document type" subtitle="Label shows accuracy %" icon={ChartBar}
          legend={passFailLegend} chart={<PassFailByType summary={summary} />} table={<PassFailTable summary={summary} />} />
        <ChartCard title="Turnaround time" subtitle={`Items by hours from received to processed · target ${summary.sla_hours}h`}
          icon={Timer} legend={turnaroundLegend(summary.sla_hours)}
          chart={<TurnaroundHistogram sla={sla} height={200} />} table={<TurnaroundTable sla={sla} />} />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-5">
        <div className="xl:col-span-2">
          <ChartCard title="Exceptions by rule" subtitle="Which checks fail most often" icon={ListChecks}
            chart={<ExceptionsByRule summary={summary} />} table={<ExceptionsByRuleTable summary={summary} />} />
        </div>
        <Card className="xl:col-span-3">
          <CardHeader title="Open exceptions" subtitle="Top of the queue · resolve to clear an item" icon={TriangleAlert}
            action={
              <button onClick={() => go('exceptions')} className="flex items-center gap-1 text-[13px] font-medium text-brand hover:underline">
                View all <ArrowRight size={14} />
              </button>} />
          <div className="px-2 pb-3 pt-3">
            <Table head={['ID', 'Type', 'Rule', 'Reason', '']}>
              {openItems.map((e) => (
                <tr key={e.key} className="hover:bg-surface-2/60">
                  <Td className="font-medium">{e.id}</Td>
                  <Td><TypeBadge type={e.type} /></Td>
                  <Td className="whitespace-nowrap">{e.rule}</Td>
                  <Td className="max-w-[340px] truncate text-ink-2" ><span title={e.reason}>{e.reason}</span></Td>
                  <Td>
                    <button onClick={() => resolve(e)}
                      className="whitespace-nowrap rounded-lg border border-line px-2.5 py-1 text-xs font-medium text-ink-2 hover:border-brand hover:text-brand">
                      Resolve
                    </button>
                  </Td>
                </tr>
              ))}
            </Table>
            {openItems.length === 0 && <div className="flex justify-center py-8"><StatusPill status="Resolved" /></div>}
          </div>
        </Card>
      </div>
    </div>
  )
}

function Skeleton() {
  return (
    <div className="grid grid-cols-1 animate-pulse gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {Array.from({ length: 8 }, (_, i) => <div key={i} className="h-32 rounded-2xl bg-surface-2" />)}
    </div>
  )
}
