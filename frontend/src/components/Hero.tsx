import { ArrowRight, CloudUpload, ShieldCheck } from 'lucide-react'
import { fmtDateTime, pct, type Summary } from '../api'

const RULES = ['3-way match', 'Duplicate invoices', 'Vendor master', 'KYC', 'Mandatory documents', 'LTV ≤ 80%', 'EMI ≤ 50% of income']

export default function Hero({ summary, go }: { summary: Summary; go: (r: string) => void }) {
  const k = summary.kpis
  return (
    <section className="relative overflow-hidden rounded-2xl border border-line hero-bg shadow-card">
      {/* faint dot grid */}
      <svg className="pointer-events-none absolute inset-0 h-full w-full text-brand opacity-[0.07]" aria-hidden>
        <defs>
          <pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.3" fill="currentColor" /></pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#dots)" />
      </svg>

      <div className="relative flex flex-col gap-6 p-6 md:flex-row md:items-center md:p-8">
        <div className="min-w-0 flex-1">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-brand">
            <ShieldCheck size={14} /> Finance operations · automated checks
          </p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight text-ink md:text-[28px]">
            Finance Document Processing &amp; Exception Checker
          </h2>
          <p className="mt-2 max-w-xl text-sm text-ink-2">
            {k.processed} invoices, loans and mortgages checked against business rules ·{' '}
            <span className="font-semibold text-ink">{pct(k.accuracy)}</span> accuracy ·{' '}
            <span className="font-semibold text-ink">{k.open_exceptions}</span> exceptions to review ·
            last run {fmtDateTime(summary.ran_at)}
          </p>
          <ul className="mt-4 flex flex-wrap gap-1.5">
            {RULES.map((r) => (
              <li key={r} className="rounded-full border border-line bg-surface/80 px-2.5 py-1 text-xs font-medium text-ink-2">{r}</li>
            ))}
          </ul>
          <div className="mt-5 flex flex-wrap gap-2">
            <button onClick={() => go('exceptions')}
              className="flex items-center gap-2 rounded-xl bg-brand px-4 py-2 text-sm font-semibold text-white shadow-card hover:brightness-110">
              Review exceptions <ArrowRight size={15} />
            </button>
            <button onClick={() => go('run')}
              className="flex items-center gap-2 rounded-xl border border-line bg-surface px-4 py-2 text-sm font-medium text-ink-2 hover:text-ink">
              <CloudUpload size={15} /> Upload files
            </button>
          </div>
        </div>
        <Illustration className="mx-auto w-full max-w-[400px] shrink-0 md:w-[400px]" />
      </div>
    </section>
  )
}

/** Hand-made illustration: documents under review, a check badge, a chart card and SLA clock. */
function Illustration({ className = '' }: { className?: string }) {
  const paper = 'var(--surface-1)'
  const line = 'var(--grid)'
  const blue = '#2a78d6'
  return (
    <svg viewBox="0 0 400 240" className={className} role="img" aria-label="Documents being checked">
      <defs>
        <linearGradient id="hero-blue" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#5598e7" /><stop offset="1" stopColor="#1c5cab" />
        </linearGradient>
        <filter id="hero-shadow" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="6" stdDeviation="8" floodColor="#0d366b" floodOpacity="0.14" />
        </filter>
      </defs>

      {/* soft backdrop blob */}
      <ellipse cx="205" cy="128" rx="170" ry="96" fill={blue} opacity="0.08" />

      {/* back document: mortgage (house) */}
      <g transform="rotate(-9 128 120)" filter="url(#hero-shadow)">
        <rect x="70" y="42" width="118" height="150" rx="12" fill={paper} stroke={line} />
        <rect x="86" y="60" width="26" height="26" rx="7" fill="#e8f1fd" />
        <path d="M92 75l7-6 7 6v7h-14z" fill="none" stroke={blue} strokeWidth="2" strokeLinejoin="round" />
        {[98, 112, 126, 140].map((y, i) => <rect key={y} x="86" y={y} width={i % 2 ? 60 : 86} height="6" rx="3" fill={line} />)}
      </g>

      {/* front document: invoice */}
      <g filter="url(#hero-shadow)">
        <rect x="132" y="34" width="132" height="172" rx="14" fill={paper} stroke={line} />
        <rect x="132" y="34" width="132" height="34" rx="14" fill="url(#hero-blue)" />
        <rect x="132" y="54" width="132" height="14" fill="url(#hero-blue)" />
        <text x="148" y="57" fill="#fff" fontSize="13" fontWeight="700" fontFamily="system-ui, sans-serif">INVOICE</text>
        <text x="236" y="57" fill="#fff" fontSize="14" fontWeight="700" fontFamily="system-ui, sans-serif">₹</text>
        {[84, 98, 112].map((y, i) => <rect key={y} x="148" y={y} width={[96, 70, 84][i]} height="6" rx="3" fill={line} />)}
        {/* line items with ticks */}
        {[132, 150, 168].map((y, i) => (
          <g key={y}>
            <circle cx="153" cy={y + 3} r="5" fill={i === 1 ? '#fbe3e3' : '#dff3df'} />
            <path d={i === 1 ? `M150.5 ${y + 0.5}l5 5m0-5l-5 5` : `M150.5 ${y + 3}l2 2 3.5-4`} fill="none"
              stroke={i === 1 ? '#d03b3b' : '#0ca30c'} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
            <rect x="164" y={y} width="56" height="6" rx="3" fill={line} />
            <rect x="228" y={y} width="22" height="6" rx="3" fill={line} />
          </g>
        ))}
        <rect x="148" y="186" width="102" height="1.5" fill={line} />
      </g>

      {/* magnifier with check */}
      <g filter="url(#hero-shadow)">
        <line x1="268" y1="150" x2="290" y2="172" stroke="#184f95" strokeWidth="9" strokeLinecap="round" />
        <circle cx="248" cy="128" r="30" fill={paper} stroke="url(#hero-blue)" strokeWidth="7" />
        <path d="M236 128l8 8 15-17" fill="none" stroke="#0ca30c" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      </g>

      {/* chart card */}
      <g filter="url(#hero-shadow)">
        <rect x="282" y="40" width="96" height="70" rx="12" fill={paper} stroke={line} />
        <rect x="294" y="52" width="40" height="5" rx="2.5" fill={line} />
        {[[296, 22], [312, 34], [328, 16], [344, 40], [360, 28]].map(([x, h]) => (
          <rect key={x} x={x} y={98 - h} width="10" height={h} rx="3" fill={x === 328 ? '#d03b3b' : blue} opacity={x === 328 ? 1 : 0.9} />
        ))}
      </g>

      {/* SLA clock badge */}
      <g filter="url(#hero-shadow)">
        <rect x="292" y="182" width="88" height="34" rx="17" fill={paper} stroke={line} />
        <circle cx="311" cy="199" r="9" fill="none" stroke={blue} strokeWidth="2.2" />
        <path d="M311 194v5l3.5 2" fill="none" stroke={blue} strokeWidth="2.2" strokeLinecap="round" />
        <text x="326" y="204" fontSize="13" fontWeight="700" fill="var(--ink)" fontFamily="system-ui, sans-serif">SLA 24h</text>
      </g>

      {/* bank badge */}
      <g filter="url(#hero-shadow)">
        <circle cx="62" cy="196" r="22" fill={paper} stroke={line} />
        <path d="M51 192h22M53 206h18M55 192v12M62 192v12M69 192v12M50 190l12-7 12 7" fill="none" stroke={blue} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      </g>
    </svg>
  )
}
