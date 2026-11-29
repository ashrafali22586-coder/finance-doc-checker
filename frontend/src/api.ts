// Typed client for the FastAPI backend. Same origin in production; proxied by Vite in development.

export type ItemType = 'Invoice' | 'Loan' | 'Mortgage'

export interface TypeSummary {
  type: ItemType | 'Total'
  processed: number
  passed: number
  failed: number
  exceptions: number
  accuracy: number
  within_sla: number
  sla_pct: number
  avg_hours: number
}

export interface Summary {
  source: string
  storage: string
  ran_at: string
  sla_hours: number
  pdf_invoices_read: number
  kpis: {
    processed: number; passed: number; failed: number; accuracy: number
    exceptions: number; open_exceptions: number; resolved_exceptions: number
    sla_pct: number; sla_breaches: number; avg_hours: number
  }
  by_type: TypeSummary[]
  by_rule: { type: ItemType; rule: string; count: number }[]
}

export interface ExceptionItem {
  key: string
  id: string
  type: ItemType
  rule: string
  reason: string
  status: 'Open' | 'Resolved'
  row: number | null
  resolved_at: string | null
}

export interface SlaItem {
  id: string
  type: ItemType
  received_at: string
  processed_at: string
  hours_taken: number
  within_sla: boolean
}

export interface SlaData {
  sla_hours: number
  count: number
  items: SlaItem[]
  histogram: { bucket: string; from: number; to: number | null; count: number; breach: boolean }[]
}

export type DocRow = Record<string, unknown> & {
  row: number
  status: 'Passed' | 'Failed'
  rules_failed: string[]
  hours_taken?: number
  within_sla?: boolean
}

export interface EmiResult {
  emi: number
  total_payable: number
  total_interest: number
  ltv: number | null
  emi_to_income: number | null
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init)
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch { /* not JSON */ }
    throw new Error(detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  summary: () => request<Summary>('/api/summary'),
  exceptions: () => request<{ count: number; items: ExceptionItem[] }>('/api/exceptions'),
  setStatus: (key: string, status: 'Open' | 'Resolved') =>
    request<ExceptionItem>(`/api/exceptions/${key}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    }),
  sla: () => request<SlaData>('/api/sla'),
  documents: (kind: 'invoices' | 'loans' | 'mortgages') =>
    request<{ type: ItemType; count: number; items: DocRow[] }>(`/api/documents/${kind}`),
  emi: (params: Record<string, number>) => {
    const qs = new URLSearchParams(Object.entries(params).map(([k, v]) => [k, String(v)]))
    return request<EmiResult>(`/api/calculator/emi?${qs}`)
  },
  analyze: (files: File[], slaHours: number) => {
    const form = new FormData()
    files.forEach((f) => form.append('files', f))
    return request<Summary>(`/api/analyze?sla_hours=${slaHours}`, { method: 'POST', body: form })
  },
  reset: (slaHours: number) => request<Summary>(`/api/reset?sla_hours=${slaHours}`, { method: 'POST' }),
  reportUrl: '/api/report.xlsx',
}

export const pct = (v: number, digits = 1) => `${(v * 100).toFixed(digits)}%`
export const inr = (v: number) =>
  '₹' + v.toLocaleString('en-IN', { maximumFractionDigits: 0 })
export const fmtDateTime = (iso: string) =>
  new Date(iso).toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' })
