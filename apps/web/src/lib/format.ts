export function fmtUSD(val: number | null | undefined, compact = false): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  if (compact) {
    const abs = Math.abs(val)
    const sign = val < 0 ? '-' : ''
    if (abs >= 1_000_000) return `${sign}$${(abs / 1_000_000).toFixed(2)}M`
    if (abs >= 1000) return `${sign}$${(abs / 1000).toFixed(abs >= 100_000 ? 0 : 1)}k`
  }
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(val)
}

export function fmtSignedUSD(val: number | null | undefined): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  const sign = val > 0 ? '+' : ''
  return `${sign}${fmtUSD(val)}`
}

export function fmtPct(val: number | null | undefined, digits = 1, isAlreadyPercent = false): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  const num = isAlreadyPercent ? val : val * 100
  return `${num.toFixed(digits)}%`
}

export function fmtMult(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—'
  if (val >= 90) return '∞ (All-Cash)'
  return `${val.toFixed(digits)}x`
}

export function trackLabel(track: string | null | undefined): string {
  const t = (track || '').toLowerCase().replace('diag:', '')
  if (t === 'flip') return 'Flip'
  if (t === 'bh') return 'Buy & Hold'
  if (t === 'brrrr') return 'BRRRR'
  return 'Unscored'
}

export function trackClasses(track: string | null | undefined): string {
  const t = (track || '').toLowerCase().replace('diag:', '')
  if (t === 'bh') return 'bg-emerald-50 text-emerald-800 border-emerald-200'
  if (t === 'flip') return 'bg-blue-50 text-blue-800 border-blue-200'
  if (t === 'brrrr') return 'bg-violet-50 text-violet-800 border-violet-200'
  return 'bg-slate-100 text-slate-600 border-slate-200'
}

export function bucketClasses(bucket: string): string {
  switch (bucket) {
    case 'PASS':
      return 'bg-emerald-50 text-emerald-800 border-emerald-200'
    case 'WATCHLIST':
      return 'bg-amber-50 text-amber-800 border-amber-200'
    case 'QUARANTINED':
      return 'bg-rose-50 text-rose-800 border-rose-200'
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200'
  }
}

export function gateLabel(key: string): string {
  const map: Record<string, string> = {
    nfp_gte_floor: 'Net Profit >= max($30k, 10% ARV)',
    margin_gte_10pct: 'Flip Margin >= 10% of ARV',
    arv_gt_list: 'ARV > List Price',
    dscr_econ_gte_100: 'Economic DSCR >= 1.00x',
    dscr_lender_gte_115: 'Lender DSCR >= 1.15x',
    dscr_lender_gte_120: 'Lender DSCR >= 1.20x (or All-Cash)',
    coc_gte_4pct: 'Cash-on-Cash >= 4.0%',
    noi_positive: 'Economic NOI > $0',
    cap_recov_gte_50pct: 'Capital Recovered >= 50%',
    not_cash_out_trap: 'Not a Cash-Out Trap (75% LTV safe)',
  }
  return map[key] || key.replaceAll('_', ' ')
}

export function friendlyFlag(flag: string | { code?: string; pi?: number; penalty?: number; reason?: string; detail?: string; message?: string }): {
  code: string
  pi: number | null
  desc: string
} {
  if (typeof flag === 'string') {
    return { code: flag, pi: null, desc: flag }
  }
  const code = flag.code || flag.reason || 'FLAG'
  const pi = flag.pi ?? flag.penalty ?? null
  const desc = flag.detail || flag.message || flag.reason || code
  return { code, pi, desc }
}
