import {
  BookOpen, Calculator, CloudUpload, Database, FileSpreadsheet, FileText, LayoutDashboard, Moon,
  ShieldCheck, Sun, Timer, TriangleAlert, type LucideIcon,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { api, fmtDateTime } from './api'
import { RefreshContext, useApi, useHashRoute } from './hooks'
import CalculatorPage from './pages/Calculator'
import Dashboard from './pages/Dashboard'
import Documents from './pages/Documents'
import Exceptions from './pages/Exceptions'
import Run from './pages/Run'
import Sla from './pages/Sla'

const NAV: { key: string; label: string; icon: LucideIcon; title: string; subtitle: string }[] = [
  { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, title: 'Overview',
    subtitle: 'Exceptions, accuracy and SLA across invoices, loans and mortgages' },
  { key: 'exceptions', label: 'Exceptions', icon: TriangleAlert, title: 'Exception queue',
    subtitle: 'Every rule failure with its reason. Resolve items as you work them' },
  { key: 'sla', label: 'SLA monitor', icon: Timer, title: 'SLA monitor',
    subtitle: 'Turnaround from received to processed, against the target' },
  { key: 'documents', label: 'Documents', icon: FileText, title: 'Documents',
    subtitle: 'Every input document with computed checks and pass / fail' },
  { key: 'run', label: 'Upload & run', icon: CloudUpload, title: 'Upload & run',
    subtitle: 'Check your own CSV files with the same rules' },
  { key: 'calculator', label: 'EMI & LTV check', icon: Calculator, title: 'EMI & LTV check',
    subtitle: 'What-if calculator for a loan or mortgage application' },
]

export default function App() {
  const [route, go] = useHashRoute()
  const [version, setVersion] = useState(0)
  // Light by default. Only an explicit click on the theme button is remembered.
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    localStorage.removeItem('theme')   // value saved by an older version
    const fromUrl = new URLSearchParams(location.search).get('theme')
    if (fromUrl === 'light' || fromUrl === 'dark') return fromUrl
    return localStorage.getItem('fdc-theme') === 'dark' ? 'dark' : 'light'
  })
  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])
  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark'
    localStorage.setItem('fdc-theme', next)
    setTheme(next)
  }

  const { data: summary } = useApi(api.summary, [version])
  const page = NAV.find((n) => n.key === route) ?? NAV[0]
  const openCount = summary?.kpis.open_exceptions

  return (
    <RefreshContext.Provider value={{ version, bump: () => setVersion((v) => v + 1) }}>
      <div className="flex min-h-full">
        {/* Sidebar */}
        <aside className="sticky top-0 hidden h-screen w-64 shrink-0 flex-col border-r border-line bg-surface px-4 py-5 text-ink-2 lg:flex">
          <div className="flex items-center gap-3 px-2">
            <span className="grid size-10 place-items-center rounded-xl bg-gradient-to-br from-[#3987e5] to-[#1c5cab] text-white shadow-md shadow-[#2a78d6]/30">
              <ShieldCheck size={22} strokeWidth={2.2} />
            </span>
            <div className="leading-tight">
              <p className="text-[15px] font-semibold text-ink">FinDoc Checker</p>
              <p className="text-xs text-muted">Exception checker</p>
            </div>
          </div>

          <nav className="mt-8 flex flex-col gap-1">
            {NAV.map(({ key, label, icon: Icon }) => {
              const active = key === page.key
              return (
                <button key={key} onClick={() => go(key)} aria-current={active ? 'page' : undefined}
                  className={`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${
                    active ? 'bg-brand-soft text-brand' : 'hover:bg-surface-2 hover:text-ink'}`}>
                  <Icon size={18} className={active ? 'text-brand' : 'text-muted group-hover:text-ink'} />
                  <span className="flex-1">{label}</span>
                  {key === 'exceptions' && openCount !== undefined && openCount > 0 && (
                    <span className="rounded-full bg-[#d03b3b] px-2 py-0.5 text-[11px] font-semibold text-white">{openCount}</span>
                  )}
                </button>
              )
            })}
          </nav>

          <div className="mt-auto space-y-3">
            <a href="/docs" target="_blank" rel="noreferrer"
              className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium hover:bg-surface-2 hover:text-ink">
              <BookOpen size={18} className="text-muted" /> API docs
            </a>
            {summary && (
              <div className="rounded-xl border border-line bg-surface-2 p-3 text-xs">
                <p className="flex items-center gap-1.5 font-medium text-ink"><Database size={13} className="text-brand" /> {summary.source}</p>
                <p className="mt-1 text-muted">Last run {fmtDateTime(summary.ran_at)}</p>
                <p className="mt-1 text-muted">Saved to {summary.storage}</p>
              </div>
            )}
          </div>
        </aside>

        {/* Main */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-10 border-b border-line bg-surface/90 backdrop-blur">
            <div className="flex items-center justify-between gap-4 px-6 py-4 lg:px-8">
              <div className="min-w-0">
                <h1 className="truncate text-xl font-semibold tracking-tight text-ink">{page.title}</h1>
                <p className="truncate text-[13px] text-ink-2">{page.subtitle}</p>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={toggleTheme}
                  aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                  className="grid size-9 place-items-center rounded-xl border border-line bg-surface text-ink-2 hover:text-ink">
                  {theme === 'dark' ? <Sun size={17} /> : <Moon size={17} />}
                </button>
                <a href={api.reportUrl}
                  className="flex items-center gap-2 rounded-xl bg-brand px-3.5 py-2 text-sm font-semibold text-white shadow-card hover:brightness-110">
                  <FileSpreadsheet size={16} /> <span className="hidden sm:inline">Excel report</span>
                </a>
              </div>
            </div>
            {/* mobile nav */}
            <nav className="flex gap-1 overflow-x-auto px-4 pb-3 lg:hidden">
              {NAV.map(({ key, label, icon: Icon }) => (
                <button key={key} onClick={() => go(key)}
                  className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium ${
                    key === page.key ? 'bg-brand text-white' : 'bg-surface text-ink-2'}`}>
                  <Icon size={14} /> {label}
                </button>
              ))}
            </nav>
          </header>

          <main className="flex-1 px-6 py-6 lg:px-8">
            {page.key === 'dashboard' && <Dashboard go={go} />}
            {page.key === 'exceptions' && <Exceptions />}
            {page.key === 'sla' && <Sla />}
            {page.key === 'documents' && <Documents />}
            {page.key === 'run' && <Run go={go} />}
            {page.key === 'calculator' && <CalculatorPage />}
          </main>
        </div>
      </div>
    </RefreshContext.Provider>
  )
}
