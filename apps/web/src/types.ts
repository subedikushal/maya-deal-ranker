export type BucketType = 'PASS' | 'WATCHLIST' | 'REJECTED' | 'QUARANTINED'
export type TrackType = 'flip' | 'bh' | 'brrrr'

export interface AppSettings {
  levered: boolean
  enforce_zcta: boolean
  n_mc: number
  seed: number
}

export interface PropertyInput {
  id: string
  address: string
  city: string
  state: string
  zip: string
  property_type: string
  beds: number | null
  baths: number | null
  sqft: number | null
  year_built: number | null
  lot_sqft: number | null
  list_price: number | null
  arv_estimate: number | null
  repair_estimate: number | null
  rent_estimate_monthly: number | null
  days_listed: number | null
  status: string
  source: string
  hoa_monthly: number | null
  verified_arv: number | null
  verified_rent: number | null
}

export interface MarketInfo {
  county: string
  tax_rate: number
  xfer_sell_pct: number
  mort_tax_pct: number
  mort_tax_min_months: number
  tdi_tx_title: boolean
  buy_fixed: number
  buy_pct: number
  sell_fixed: number
  fmr_3br: number
  zip_safmr: number | null
}

export interface DataFlag {
  code?: string
  penalty?: number
  pi?: number
  reason?: string
  detail?: string
  message?: string
}

export interface DataQuality {
  quarantined: boolean
  quarantine_reasons: string[]
  partial_blocks: string[]
  flags: Array<DataFlag | string>
  flag_codes: string[]
  confidence_C: number
  gamma: number
  fmr_benchmark: number | null
  rent_vs_fmr_ratio: number | null
  dom_leverage_signal?: boolean | string | null
}

export interface GateResult {
  passed: boolean
  checks: Record<string, boolean>
}

export interface ScoreResult {
  s_raw: number
  s_adj: number
  pillars?: Record<string, number>
  p10_metric: number
  p_clear_hurdle?: number
  p10_margin_arv?: number
}

export interface FlipMetrics {
  p: number
  arv: number
  r0: number
  r_tot: number
  c_cont: number
  r_psf: number
  d_rehab: number
  d_list: number
  d_hold: number
  c_buy: number
  c_sell: number
  tdi_tx: number
  tax_hold: number
  ins_hold: number
  util_hold: number
  hoa_mo: number
  hoa_imputed: boolean
  hoa_hold: number
  c_nd: number
  loan: number
  tpc: number
  peak_cash: number
  nfp: number
  margin_arv: number
  coc: number
  ear: number
  ear_30d: number
  xirr: number | null
  mao: number
  req_discount_pct: number
}

export interface OpexBreakdown {
  gsr: number
  vac: number
  egi: number
  pm: number
  maint: number
  capex: number
  lease: number
  tax_yr: number
  ins_yr: number
  hoa_yr: number
  total_opex_econ: number
  noi_econ: number
  noi_lender?: number
}

export interface BhMetrics {
  p: number
  val_basis: number
  r0: number
  r_tot: number
  rent_mo: number
  opex: OpexBreakdown
  loan: number
  mort_tax: number
  c_buy: number
  b_all: number
  e0: number
  pmt: number
  ads: number
  pitia: number
  cf_yr: number
  cf_mo: number
  coc: number
  cap_all_in: number
  dscr_econ: number | null
  dscr_lender: number | null
  ber_exact: number | null
  irr_5yr: number | null
}

export interface BrrrrMetrics {
  p: number
  arv: number
  r0: number
  r_tot: number
  rent_mo: number
  c_pre: number
  l_refi: number
  ltv_actual: number
  cash_back: number
  clid: number
  cap_recov_pct: number
  surplus: number
  cf_mo: number
  dscr_econ: number | null
  dscr_lender: number | null
  status_badge: string
  opex: OpexBreakdown
  irr_5yr: number | null
  unconstrained_75: {
    status_badge: string
    cf_mo?: number
    dscr_econ?: number | null
    dscr_lender?: number | null
  }
}

export interface McResults {
  flip: {
    nfp_p10: number
    nfp_p50: number
    nfp_p90: number
    cvar95: number
    p_loss: number
    p_clear_hurdle: number
    p10_margin_arv: number
    arv_post_shrinkage: number
  } | null
  bh: {
    cf_mo_p10: number
    cf_mo_p50?: number
    cf_mo_p90?: number
    dscr_econ_p10: number
    p_cf_neg: number
    cvar95_cf_mo?: number
  } | null
  brrrr: {
    cf_mo_p10: number
    dscr_econ_p10: number
    p_cf_neg?: number
  } | null
}

export interface Breakevens {
  flip_be_arv: number | null
  flip_be_arv_cushion_pct: number | null
  flip_be_rehab_headroom: number | null
  bh_be_rent: number | null
  bh_be_rent_cushion_pct: number | null
  bh_be_rate_pct: number | null
  brrrr_be_arv_clid0: number | null
}

export interface RankedListing {
  id: string
  rank_overall: number
  eligible_rank: number | null
  decision_bucket: BucketType
  is_top_3: boolean
  conditional_pick: boolean
  recommended_strategy: string
  best_track: TrackType | null
  passing_tracks: TrackType[]
  final_score: number
  raw_strategy_score: number | null
  diag_track: TrackType | null
  diag_score: number | null
  score_breakdown: string
  rank_explanation: string
  market_lookup_tier: string
  tax_rate_used: number | null
  hoa_used: number
  hoa_imputed: boolean
  is_shortlisted: boolean
  notes: string
  verified_arv: number | null
  verified_rent: number | null
  hoa_monthly_override: number | null
  updated_at: string | null
  prop: PropertyInput
  market: MarketInfo
  dq: DataQuality
  gates: Partial<Record<TrackType, GateResult>>
  scores: Partial<Record<TrackType, ScoreResult>>
  flip: FlipMetrics | null
  flip_cash: FlipMetrics | null
  bh: BhMetrics | null
  brrrr: BrrrrMetrics | null
  mc: McResults
  breakevens: Breakevens
}

export interface ListingsSummary {
  total: number
  pass: number
  watchlist: number
  rejected: number
  quarantined: number
  shortlisted: number
  non_zcta_count: number
  non_zcta_quarantined: number
  by_strategy: Record<TrackType, number>
}

export interface ListingsResponse {
  engine_version: string
  computed_at: string
  compute_ms: number
  settings: AppSettings
  summary: ListingsSummary
  top_3_ids: string[]
  top_3: RankedListing[]
  listings: RankedListing[]
  filtered_count?: number
}

export interface SimEvalSnapshot {
  bucket: BucketType
  best_track: TrackType | null
  passing_tracks: TrackType[]
  final_score: number
  confidence_C: number
  gamma: number
  flag_codes: string[]
  flip: FlipMetrics | null
  bh: BhMetrics | null
  brrrr: BrrrrMetrics | null
  mc: McResults
  breakevens: Breakevens
  effective_r0: number
  effective_perm_rate: number
  effective_bridge_rate: number
}

export interface SimulateResponse {
  id: string
  compute_ms: number
  baseline: SimEvalSnapshot
  stressed: SimEvalSnapshot
  deltas: {
    final_score: number | null
    flip_nfp: number | null
    flip_margin_arv: number | null
    flip_p_clear_hurdle: number | null
    flip_p10_nfp: number | null
    bh_cf_mo: number | null
    bh_dscr_econ: number | null
    bh_coc: number | null
    verdict_changed: boolean
  }
}

export interface AssumptionsResponse {
  settings: AppSettings
  constants: {
    bridge: Record<string, number>
    permanent_loan: Record<string, number>
    flip_resale: Record<string, number>
    rental_opex: Record<string, number>
    scoring_anchors: Record<TrackType, Array<{ pillar: string; lo: string; hi: string; weight: string }>>
  }
}
