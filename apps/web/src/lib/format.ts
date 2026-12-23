import type { RankedListing, TrackType } from '../types'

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

export function cleanCounty(name: string | null | undefined): string {
  if (!name) return 'Local County'
  return name.replace(/\s*\(pre-fix\)/gi, '').trim()
}

export type DataTrustLevel = 'Strong' | 'Good' | 'Verify' | 'Caution'

export function dataTrustLabel(c: number): DataTrustLevel {
  if (c >= 0.85) return 'Strong'
  if (c >= 0.75) return 'Good'
  if (c >= 0.65) return 'Verify'
  return 'Caution'
}

export function dataTrustBarClass(c: number): string {
  if (c >= 0.85) return 'bg-emerald-500'
  if (c >= 0.75) return 'bg-emerald-400'
  if (c >= 0.65) return 'bg-amber-500'
  return 'bg-rose-500'
}

export function dataTrustTextClass(c: number): string {
  if (c >= 0.75) return 'text-emerald-700'
  if (c >= 0.65) return 'text-amber-700'
  return 'text-rose-700'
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
    nfp_gte_floor: 'Profit >= max($30k, 10% of ARV)',
    margin_gte_10pct: 'Flip margin >= 10% of ARV',
    arv_gt_list: 'ARV higher than list price',
    dscr_econ_gte_100: 'Rent covers all costs + loan (1.00x)',
    dscr_lender_gte_115: 'Lender debt coverage >= 1.15x',
    dscr_lender_gte_120: 'Lender debt coverage >= 1.20x (or All-Cash)',
    coc_gte_4pct: 'Cash-on-cash return >= 4.0%',
    noi_positive: 'Net operating income > $0',
    cap_recov_gte_50pct: 'Refi returns >= 50% of cash invested',
    not_cash_out_trap: 'Safe after 75% LTV refi (no cash-out trap)',
  }
  return map[key] || key.replaceAll('_', ' ')
}

export function friendlyFlagReason(code: string, fallback?: string): string {
  if (!code) return fallback || 'Data issue — verify before bidding'
  if (code.startsWith('NON_RESIDENTIAL_ZIP')) {
    return 'PO-Box / non-residential ZIP — confirm street address'
  }
  if (code.startsWith('NON_ACTIVE')) {
    const st = code.split(':')[1] || 'Off-market'
    return `Listing status is "${st}" (not actively for sale)`
  }

  const map: Record<string, string> = {
    NEW_STATUS_STALE: 'Marked "New" but listed over 30 days — confirm status',
    SRC_PARTNER_FEED: 'Unverified partner feed — double-check comps & condition',
    SRC_UNVERIFIED_FEED: 'Unverified partner feed — double-check comps & condition',
    SRC_SEMI_VERIFIED: 'Wholesaler / auction feed — verify title & comps',
    SRC_LEGACY_SYSTEM: 'Older legacy listing feed — verify price & availability',
    SRC_COUNTY_RECORDS: 'County records only — verify interior, ARV & rent',
    STATE_DEFAULT: 'Using state average tax rate — verify exact county taxes',
    MARKET_STATE_DEFAULT: 'Using state average tax rate — verify exact county taxes',
    MARKET_NATIONAL_DEFAULT: 'Using national fallback taxes & rents — verify local numbers',
    HOA_IMPUTED: 'Missing HOA fee — estimated $250/mo, confirm actual dues',
    HOA_MISSING_ATTACHED: 'Missing HOA fee — estimated $250/mo, confirm actual dues',
    REPAIR_UNDERSTATED: 'Rehab budget looks low for home age — get contractor bid',
    ZERO_REHAB_OLD_BUILD: '$0 rehab on older home — minimum repair buffer added',
    ARV_OUTLIER_LOW: 'ARV/sqft looks unusually low for area — verify resale comps',
    ARV_OUTLIER_HIGH: 'ARV/sqft looks unusually high for area — verify resale comps',
    RENT_OUTLIER_HIGH: 'Rent estimate well above local HUD benchmark — verify comps',
    RENT_OUTLIER_LOW: 'Rent estimate well below local HUD benchmark — verify comps',
    ARV_MISSING: 'No ARV provided — Flip & BRRRR paused (Buy & Hold runs)',
    RENT_MISSING: 'No rent provided — rentals paused (Flip runs)',
    YEAR_BUILT_MISSING: 'Year built missing — assumed 1990 for repair checks',
    LAYOUT_OBSOLESCENCE: 'Unusual bed/bath ratio — may narrow resale buyer pool',
    TH_LOT_ANOMALY: 'Oversized lot for townhome/condo — check listing specs',
    SQFT_PER_BED_ANOMALY: 'Sqft per bedroom looks tiny — verify room count & sqft',
    ZCTA_MASTER_UNAVAILABLE: 'Offline ZIP master list missing — basic PO-Box check only',
    DUPLICATE_ADDRESS_ZIP: 'Duplicate address/ZIP detected in inbox',
    INVALID_SQFT: 'Missing or invalid square footage',
    INVALID_LIST_PRICE: 'Missing or invalid list price',
    MISSING_ARV_AND_RENT: 'Both ARV and rent estimate are missing',
    LIST_GT_150PCT_ARV: 'List price is more than 150% of ARV',
    INVALID_REPAIR_ESTIMATE: 'Negative repair estimate',
    INVALID_BEDS_BATHS: 'Negative beds or baths value',
  }

  return map[code] || fallback || code.replaceAll('_', ' ').toLowerCase()
}

export function friendlyQuarantineReason(code: string): string {
  return friendlyFlagReason(code, code.replaceAll('_', ' '))
}

export function friendlyFlag(
  flag:
    | string
    | { code?: string; pi?: number; penalty?: number; reason?: string; detail?: string; message?: string },
): {
  code: string
  pi: number | null
  desc: string
  detail: string | null
} {
  if (typeof flag === 'string') {
    return {
      code: flag,
      pi: null,
      desc: friendlyFlagReason(flag),
      detail: null,
    }
  }
  const code = flag.code || flag.reason || 'FLAG'
  const pi = flag.pi ?? flag.penalty ?? null
  const rawDetail = flag.detail || flag.message || null
  const desc = friendlyFlagReason(code, rawDetail || code)
  return {
    code,
    pi,
    desc,
    detail: rawDetail && rawDetail !== code ? rawDetail : null,
  }
}

export function topVerifyHint(item: RankedListing): string | null {
  const parsed = item.dq.flags
    .map((f) => friendlyFlag(f))
    .filter((f) => f.code !== 'ZCTA_MASTER_UNAVAILABLE')
    .sort((a, b) => (b.pi ?? 0) - (a.pi ?? 0))

  if (parsed.length === 0) {
    if (item.dq.confidence_C < 0.75) {
      return 'double-check comps, rehab bid & taxes before offering'
    }
    return null
  }
  const top = parsed[0]
  // Keep compact for cards
  const shortMap: Record<string, string> = {
    SRC_UNVERIFIED_FEED: 'unverified partner feed comps & condition',
    SRC_PARTNER_FEED: 'unverified partner feed comps & condition',
    SRC_LEGACY_SYSTEM: 'stale legacy feed price & status',
    SRC_SEMI_VERIFIED: 'title & wholesaler comps',
    SRC_COUNTY_RECORDS: 'interior condition, ARV & rent',
    NEW_STATUS_STALE: 'listing status ("New" but >30 days old)',
    REPAIR_UNDERSTATED: 'contractor rehab bid (looks low for age)',
    ZERO_REHAB_OLD_BUILD: 'contractor rehab bid ($0 on older home)',
    HOA_MISSING_ATTACHED: 'actual HOA dues ($250/mo imputed)',
    HOA_IMPUTED: 'actual HOA dues ($250/mo imputed)',
    RENT_OUTLIER_HIGH: 'rent comps (well above local benchmark)',
    RENT_OUTLIER_LOW: 'rent comps (well below local benchmark)',
    ARV_OUTLIER_LOW: 'resale comps (ARV/sqft looks low)',
    ARV_OUTLIER_HIGH: 'resale comps (ARV/sqft looks high)',
    LAYOUT_OBSOLESCENCE: 'bed/bath layout & buyer demand',
    SQFT_PER_BED_ANOMALY: 'sqft & bedroom count accuracy',
    TH_LOT_ANOMALY: 'lot size & property type',
    MARKET_STATE_DEFAULT: 'exact county property tax rate',
    MARKET_NATIONAL_DEFAULT: 'local taxes & rent benchmark',
    YEAR_BUILT_MISSING: 'actual year built',
    ARV_MISSING: 'resale ARV comps',
    RENT_MISSING: 'monthly market rent',
  }
  return shortMap[top.code] || top.desc
}

export function buildTakeaway(item: RankedListing): string {
  const track = item.best_track || item.diag_track
  const trust = dataTrustLabel(item.dq.confidence_C)
  let base = ''

  if (item.decision_bucket === 'QUARANTINED') {
    const reason = item.dq.quarantine_reasons[0]
    return reason ? `Blocked: ${friendlyQuarantineReason(reason)}.` : 'Blocked due to incomplete or off-market data.'
  }

  if (track === 'flip' && item.flip) {
    const odds = item.mc.flip?.p_clear_hurdle
    base = `Est. ${fmtUSD(item.flip.nfp, true)} flip profit (${fmtPct(item.flip.margin_arv, 1)} margin)${
      odds !== undefined && odds !== null ? `, ${fmtPct(odds, 0)} odds ≥10%` : ''
    }`
  } else if (track === 'brrrr' && item.brrrr) {
    base = `Refi returns ${fmtPct(item.brrrr.cap_recov_pct, 0)} of cash with ${fmtUSD(item.brrrr.cf_mo)}/mo cash flow`
  } else if (item.bh) {
    base = `${fmtUSD(item.bh.cf_mo)}/mo cash flow at ${fmtPct(item.bh.coc, 1)} cash-on-cash (${fmtMult(item.bh.dscr_econ)} DSCR)`
  } else {
    base = item.rank_explanation
  }

  if (item.conditional_pick) {
    const hint = topVerifyHint(item)
    return `${base}. Verify first: ${hint || 'confirm key assumptions'}.`
  }

  if (item.decision_bucket === 'PASS') {
    const dom = item.prop.days_listed ?? 0
    if (dom >= 45 && track === 'flip' && item.flip && item.flip.req_discount_pct > 0) {
      return `${base} — ${dom}d on market gives negotiation leverage.`
    }
    return `${base} · ${trust} data trust.`
  }

  return base
}

export interface ScoreMathLine {
  label: string
  score: number
  weight: number
}

export interface ScoreMathBreakdown {
  track: TrackType
  lines: ScoreMathLine[]
  sRaw: number
  gamma: number
  c: number
  sAdj: number
}

export function getScoreMath(item: RankedListing): ScoreMathBreakdown | null {
  const track = item.best_track || item.diag_track
  if (!track) return null
  const sc = item.scores[track]
  if (!sc) return null
  const pl = sc.pillars
  if (!pl) return null

  let lines: ScoreMathLine[] = []
  if (track === 'flip') {
    lines = [
      { label: 'Profit margin score', score: pl.margin ?? 0, weight: 0.3 },
      { label: 'Annualized speed score', score: pl.ear_30d ?? 0, weight: 0.25 },
      { label: 'Odds ≥10% hurdle score', score: pl.p_clear ?? 0, weight: 0.45 },
    ]
  } else if (track === 'bh') {
    lines = [
      { label: 'Cash-on-cash score', score: pl.coc ?? 0, weight: 0.35 },
      { label: 'Worst-case DSCR (P10) score', score: pl.dscr_p10 ?? 0, weight: 0.3 },
      { label: '5-yr IRR score', score: pl.irr_5yr ?? 0, weight: 0.35 },
    ]
  } else {
    lines = [
      { label: 'Cash recovery score', score: pl.cap_recov ?? 0, weight: 0.4 },
      { label: 'Worst-case DSCR (P10) score', score: pl.dscr_p10 ?? 0, weight: 0.3 },
      { label: '5-yr IRR score', score: pl.irr_5yr ?? 0, weight: 0.3 },
    ]
  }

  return {
    track,
    lines,
    sRaw: sc.s_raw,
    gamma: item.dq.gamma,
    c: item.dq.confidence_C,
    sAdj: sc.s_adj,
  }
}

export function firstFailedGateLabel(item: RankedListing): string | null {
  const track = item.best_track || item.diag_track
  if (!track) return null
  const gate = item.gates[track]
  if (!gate || gate.passed) return null
  const failedKey = Object.entries(gate.checks).find(([, ok]) => !ok)?.[0]
  if (!failedKey) return null
  return `Missed: ${gateLabel(failedKey)}`
}
