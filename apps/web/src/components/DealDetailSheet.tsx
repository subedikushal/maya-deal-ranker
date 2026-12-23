import {
  AlertTriangle,
  CheckCircle2,
  FlaskConical,
  Loader2,
  Save,
  Star,
  Trash2,
  X,
  XCircle,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import {
  bucketClasses,
  fmtMult,
  fmtPct,
  fmtSignedUSD,
  fmtUSD,
  friendlyFlag,
  gateLabel,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { RankedListing, SimulateResponse, TrackType } from '../types'

interface DealDetailSheetProps {
  listing: RankedListing | null
  globalLevered: boolean
  onClose: () => void
  onToggleShortlist: (id: string, next: boolean) => void
  onSavedNotes: (id: string, notes: string) => void
  onSavedOverrides: (
    id: string,
    payload: { verified_arv?: number | null; verified_rent?: number | null; hoa_monthly?: number | null },
  ) => Promise<void>
  onDelete: (id: string) => Promise<void>
}

function Row({ label, value, bold = false, accent = '' }: { label: string; value: string; bold?: boolean; accent?: string }) {
  return (
    <div className={`flex items-center justify-between gap-3 py-1.5 text-xs sm:text-sm ${bold ? 'border-t border-slate-200 pt-2 font-bold' : ''}`}>
      <span className={bold ? 'text-slate-900' : 'text-slate-600'}>{label}</span>
      <span className={`font-mono tabular-nums ${bold ? 'text-slate-900' : 'text-slate-800'} ${accent}`}>
        {value}
      </span>
    </div>
  )
}

export function DealDetailSheet({
  listing,
  globalLevered,
  onClose,
  onToggleShortlist,
  onSavedNotes,
  onSavedOverrides,
  onDelete,
}: DealDetailSheetProps) {
  const [strategyTab, setStrategyTab] = useState<TrackType>('bh')
  const [notes, setNotes] = useState('')
  const [savingNotes, setSavingNotes] = useState(false)
  const [notesSavedAt, setNotesSavedAt] = useState<string | null>(null)

  // Sensitivity Lab state
  const [repairShock, setRepairShock] = useState(0)
  const [arvShock, setArvShock] = useState(0)
  const [rateShockBps, setRateShockBps] = useState(0)
  const [holdDelay, setHoldDelay] = useState(0)
  const [simLevered, setSimLevered] = useState(globalLevered)
  const [verArvInput, setVerArvInput] = useState('')
  const [verRentInput, setVerRentInput] = useState('')
  const [hoaInput, setHoaInput] = useState('')
  const [simResult, setSimResult] = useState<SimulateResponse | null>(null)
  const [simLoading, setSimLoading] = useState(false)
  const [simError, setSimError] = useState<string | null>(null)
  const [savingOverrides, setSavingOverrides] = useState(false)
  const [overrideStatus, setOverrideStatus] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    if (!listing) return
    setStrategyTab(listing.best_track || listing.diag_track || 'bh')
    setNotes(listing.notes || '')
    setNotesSavedAt(null)
    setRepairShock(0)
    setArvShock(0)
    setRateShockBps(0)
    setHoldDelay(0)
    setSimLevered(globalLevered)
    setVerArvInput(listing.verified_arv ? String(listing.verified_arv) : '')
    setVerRentInput(listing.verified_rent ? String(listing.verified_rent) : '')
    setHoaInput(listing.hoa_monthly_override !== null ? String(listing.hoa_monthly_override) : '')
    setSimResult(null)
    setSimError(null)
    setOverrideStatus(null)
  }, [listing?.id, globalLevered])

  if (!listing) return null

  const activeGate = listing.gates[strategyTab]
  const activeScore = listing.scores[strategyTab]

  async function runSimulation(overrides?: {
    repairShock?: number
    arvShock?: number
    rateShockBps?: number
    holdDelay?: number
    simLevered?: boolean
  }) {
    if (!listing) return
    setSimLoading(true)
    setSimError(null)
    try {
      const rPct = overrides?.repairShock ?? repairShock
      const aPct = overrides?.arvShock ?? arvShock
      const bps = overrides?.rateShockBps ?? rateShockBps
      const hd = overrides?.holdDelay ?? holdDelay
      const lev = overrides?.simLevered ?? simLevered
      const vArv = verArvInput.trim() ? Number(verArvInput) : null
      const vRent = verRentInput.trim() ? Number(verRentInput) : null
      const hOv = hoaInput.trim() ? Number(hoaInput) : null
      const res = await api.simulate(listing.id, {
        repair_shock_pct: rPct / 100,
        arv_shock_pct: aPct / 100,
        rate_shock_bps: bps,
        hold_delay_days: hd,
        levered: lev,
        verified_arv: vArv && vArv > 0 ? vArv : null,
        verified_rent: vRent && vRent > 0 ? vRent : null,
        hoa_override: hOv !== null && !Number.isNaN(hOv) && hOv >= 0 ? hOv : null,
        n_mc: 1500,
      })
      setSimResult(res)
    } catch (err) {
      setSimError(err instanceof Error ? err.message : 'Simulation failed')
    } finally {
      setSimLoading(false)
    }
  }

  function applyPreset(preset: 'base' | 'rep20' | 'arv10' | 'rate150' | 'hold30' | 'cash') {
    const next = {
      repairShock: preset === 'rep20' ? 20 : 0,
      arvShock: preset === 'arv10' ? -10 : 0,
      rateShockBps: preset === 'rate150' ? 150 : 0,
      holdDelay: preset === 'hold30' ? 30 : 0,
      simLevered: preset === 'cash' ? false : globalLevered,
    }
    setRepairShock(next.repairShock)
    setArvShock(next.arvShock)
    setRateShockBps(next.rateShockBps)
    setHoldDelay(next.holdDelay)
    setSimLevered(next.simLevered)
    void runSimulation(next)
  }

  async function handleSaveNotes() {
    if (!listing) return
    setSavingNotes(true)
    try {
      await api.saveNotes(listing.id, notes)
      onSavedNotes(listing.id, notes)
      setNotesSavedAt('Saved')
    } finally {
      setSavingNotes(false)
    }
  }

  async function handleSaveOverrides() {
    if (!listing) return
    setSavingOverrides(true)
    setOverrideStatus(null)
    try {
      const vArv = verArvInput.trim() ? Number(verArvInput) : null
      const vRent = verRentInput.trim() ? Number(verRentInput) : null
      const hOv = hoaInput.trim() ? Number(hoaInput) : null
      await onSavedOverrides(listing.id, {
        verified_arv: vArv && vArv > 0 ? vArv : null,
        verified_rent: vRent && vRent > 0 ? vRent : null,
        hoa_monthly: hOv !== null && !Number.isNaN(hOv) && hOv >= 0 ? hOv : null,
      })
      setOverrideStatus('Saved & inbox re-ranked')
    } catch (err) {
      setOverrideStatus(err instanceof Error ? err.message : 'Save failed')
    } finally {
      setSavingOverrides(false)
    }
  }

  async function handleDelete() {
    if (!listing) return
    setDeleting(true)
    try {
      await onDelete(listing.id)
      onClose()
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/45" onClick={onClose}>
      <aside
        className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Sticky Top Verdict Header */}
        <div className="border-b border-slate-200 bg-white px-4 py-3.5 sm:px-6">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-xs font-bold text-white tabular-nums">
                  #{listing.rank_overall}
                </span>
                <span className="font-mono text-xs font-medium text-slate-500">{listing.id}</span>
                <span className={`rounded border px-2 py-0.5 text-xs font-semibold ${bucketClasses(listing.decision_bucket)}`}>
                  {listing.decision_bucket}
                </span>
                <span className={`rounded border px-2 py-0.5 text-xs font-semibold ${trackClasses(listing.best_track || listing.diag_track)}`}>
                  {listing.best_track ? trackLabel(listing.best_track) : `diag: ${trackLabel(listing.diag_track)}`}
                </span>
                {listing.conditional_pick && (
                  <span className="inline-flex items-center gap-1 rounded border border-amber-200 bg-amber-50 px-2 py-0.5 text-xs font-semibold text-amber-800">
                    <AlertTriangle className="h-3 w-3" /> CONDITIONAL
                  </span>
                )}
              </div>
              <h2 className="mt-1.5 truncate text-lg font-bold text-slate-900">{listing.prop.address}</h2>
              <p className="text-xs text-slate-500">
                {listing.prop.city}, {listing.prop.state} {listing.prop.zip} · {listing.prop.property_type} ·{' '}
                {listing.prop.beds ?? '—'}bd/{listing.prop.baths ?? '—'}ba ·{' '}
                {listing.prop.sqft ? `${Math.round(listing.prop.sqft).toLocaleString()} sqft` : '—'} · Built{' '}
                {listing.prop.year_built ?? '—'} · {listing.prop.days_listed ?? 0} DOM · {listing.prop.source}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <button
                type="button"
                onClick={() => onToggleShortlist(listing.id, !listing.is_shortlisted)}
                className={`flex h-10 w-10 items-center justify-center rounded-lg border transition ${
                  listing.is_shortlisted
                    ? 'border-amber-300 bg-amber-50 text-amber-700'
                    : 'border-slate-200 bg-white text-slate-500 hover:bg-slate-50'
                }`}
                aria-label="Toggle shortlist"
              >
                <Star className={`h-4 w-4 ${listing.is_shortlisted ? 'fill-amber-400 text-amber-500' : ''}`} />
              </button>
              <button
                type="button"
                onClick={onClose}
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
                aria-label="Close detail"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
          </div>

          <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-2.5 text-center">
            <div>
              <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Final Score</p>
              <p className="tabular-nums text-lg font-bold text-slate-900">
                {listing.decision_bucket === 'PASS' ? listing.final_score.toFixed(1) : '—'}
              </p>
            </div>
            <div>
              <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Confidence C</p>
              <p className="tabular-nums text-lg font-bold text-slate-900">
                {listing.dq.confidence_C.toFixed(2)}{' '}
                <span className="text-[11px] font-normal text-slate-500">(γ={listing.dq.gamma.toFixed(2)})</span>
              </p>
            </div>
            <div>
              <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">List / Eff. ARV</p>
              <p className="tabular-nums text-sm font-bold text-slate-900 leading-7">
                {fmtUSD(listing.prop.list_price, true)} / {fmtUSD(listing.verified_arv ?? listing.prop.arv_estimate, true)}
              </p>
            </div>
          </div>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 space-y-5 overflow-y-auto px-4 py-5 sm:px-6">
          {/* Why Ranked Here */}
          <section className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-2">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-700">Why Ranked Here</h3>
            <p className="text-sm leading-relaxed text-slate-800">{listing.rank_explanation}</p>
            {listing.score_breakdown && (
              <p className="rounded-lg bg-white px-3 py-2 font-mono text-[11px] text-slate-700 border border-slate-200/80">
                {listing.score_breakdown}
              </p>
            )}
            {listing.dq.quarantine_reasons.length > 0 && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
                <strong>Quarantine reasons:</strong> {listing.dq.quarantine_reasons.join(' · ')}
              </div>
            )}
            {listing.dq.flags.length > 0 && (
              <div className="space-y-1 pt-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Data Quality Flags</p>
                <div className="flex flex-wrap gap-1.5">
                  {listing.dq.flags.map((f, idx) => {
                    const parsed = friendlyFlag(f)
                    return (
                      <span
                        key={`${parsed.code}-${idx}`}
                        className="inline-flex items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono text-[11px] text-amber-900"
                        title={parsed.desc}
                      >
                        {parsed.code}
                        {parsed.pi !== null ? ` (−${parsed.pi.toFixed(2)})` : ''}
                      </span>
                    )
                  })}
                </div>
              </div>
            )}
          </section>

          {/* 3-Strategy Tabs */}
          <section className="space-y-3">
            <div className="flex gap-1.5 rounded-xl bg-slate-100 p-1">
              {(['bh', 'flip', 'brrrr'] as TrackType[]).map((t) => {
                const passed = listing.gates[t]?.passed
                const active = strategyTab === t
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setStrategyTab(t)}
                    className={`flex h-10 flex-1 items-center justify-center gap-1.5 rounded-lg text-xs font-semibold transition ${
                      active ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <span>{trackLabel(t)}</span>
                    {passed !== undefined && (
                      passed ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5 text-rose-500" />
                      )
                    )}
                  </button>
                )
              })}
            </div>

            {/* Stage-1 Gates */}
            {activeGate && (
              <div className="rounded-xl border border-slate-200 p-3.5">
                <div className="mb-2 flex items-center justify-between">
                  <h4 className="text-xs font-bold uppercase tracking-wide text-slate-700">
                    Stage-1 Non-Compensatory Gates ({trackLabel(strategyTab)})
                  </h4>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                      activeGate.passed ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                    }`}
                  >
                    {activeGate.passed ? 'PASSED ALL' : 'BLOCKED'}
                  </span>
                </div>
                <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                  {Object.entries(activeGate.checks).map(([k, ok]) => (
                    <div key={k} className="flex items-center gap-2 text-xs">
                      {ok ? (
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-600" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5 shrink-0 text-rose-500" />
                      )}
                      <span className={ok ? 'text-slate-700' : 'font-semibold text-rose-800'}>
                        {gateLabel(k)}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Underwriting Waterfall */}
            {strategyTab === 'flip' && listing.flip && (
              <div className="rounded-xl border border-slate-200 p-4">
                <h4 className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-700">
                  Flip Waterfall · County Tax ({listing.market.county}: {fmtPct(listing.tax_rate_used, 2)})
                </h4>
                <Row label="Purchase Price (P)" value={fmtUSD(listing.flip.p)} />
                <Row label={`Rehab + Contingency (${fmtPct(listing.flip.c_cont, 1)})`} value={fmtUSD(listing.flip.r_tot)} />
                <Row label="Buy Closing + Title / Mort Tax" value={fmtUSD(listing.flip.c_buy)} />
                <Row label={`Hold Costs (${Math.round(listing.flip.d_hold)}d: tax/ins/util/HOA)`} value={fmtUSD(listing.flip.c_nd)} />
                <Row label={`HOA Used${listing.flip.hoa_imputed ? ' (imputed)' : ''}`} value={`${fmtUSD(listing.flip.hoa_mo)}/mo`} />
                <Row label="Sell Costs (Comm 5.5% + Conc 1% + Transfer/TDI)" value={fmtUSD(listing.flip.c_sell)} />
                <Row label="Gross Resale (Raw / Eff. ARV)" value={fmtUSD(listing.flip.arv)} />
                <Row label="Net Flip Profit (NFP)" value={fmtSignedUSD(listing.flip.nfp)} bold accent={listing.flip.nfp >= 0 ? 'text-emerald-700' : 'text-rose-700'} />
                <Row label="Flip Margin / ARV" value={fmtPct(listing.flip.margin_arv, 2)} />
                <Row label="EAR (+30d buffer) / XIRR" value={`${fmtPct(listing.flip.ear_30d, 1)} / ${fmtPct(listing.flip.xirr, 1)}`} />
                <Row label="Peak Cash Required" value={fmtUSD(listing.flip.peak_cash)} />
                <Row label="Max Allowable Offer (MAO)" value={`${fmtUSD(listing.flip.mao)} (req ${fmtPct(listing.flip.req_discount_pct, 1)} disc)`} />
              </div>
            )}

            {strategyTab === 'bh' && listing.bh && (
              <div className="rounded-xl border border-slate-200 p-4">
                <h4 className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-700">
                  Buy & Hold Annual / Monthly Waterfall ({listing.market.county})
                </h4>
                <Row label="Gross Scheduled Rent (Annual)" value={fmtUSD(listing.bh.opex.gsr)} />
                <Row label="Effective Gross Income (after 7% vac)" value={fmtUSD(listing.bh.opex.egi)} />
                <Row label="Operating Expenses (PM/Maint/CapEx/Tax/Ins/HOA)" value={`-${fmtUSD(listing.bh.opex.total_opex_econ)}`} />
                <Row label={`Tax Rate (${listing.market.county})`} value={fmtPct(listing.tax_rate_used, 2)} />
                <Row label={`HOA Used${listing.hoa_imputed ? ' (imputed)' : ''}`} value={`${fmtUSD(listing.hoa_used)}/mo`} />
                <Row label="Economic NOI (Annual)" value={fmtUSD(listing.bh.opex.noi_econ)} bold />
                <Row label="Annual Debt Service (ADS)" value={`-${fmtUSD(listing.bh.ads)}`} />
                <Row label="Monthly Cash Flow" value={fmtSignedUSD(listing.bh.cf_mo)} bold accent={listing.bh.cf_mo >= 0 ? 'text-emerald-700' : 'text-rose-700'} />
                <Row label="Cash-on-Cash / All-In Cap Rate" value={`${fmtPct(listing.bh.coc, 2)} / ${fmtPct(listing.bh.cap_all_in, 2)}`} />
                <Row label="Economic DSCR / Lender DSCR" value={`${fmtMult(listing.bh.dscr_econ)} / ${fmtMult(listing.bh.dscr_lender)}`} />
                <Row label="5-Year Levered IRR (2% apprec)" value={fmtPct(listing.bh.irr_5yr, 1)} />
                <Row label="Break-Even Occupancy (BER)" value={fmtPct(listing.bh.ber_exact, 1)} />
                <Row label="Initial Equity Needed (E0)" value={fmtUSD(listing.bh.e0)} />
              </div>
            )}

            {strategyTab === 'brrrr' && listing.brrrr && (
              <div className="rounded-xl border border-slate-200 p-4">
                <div className="mb-2 flex items-center justify-between">
                  <h4 className="text-xs font-bold uppercase tracking-wide text-slate-700">
                    BRRRR Auto-Sized LTV Waterfall
                  </h4>
                  <span className="rounded bg-violet-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-violet-800">
                    {listing.brrrr.status_badge}
                  </span>
                </div>
                <Row label="Pre-Refi All-In Cost (C_pre)" value={fmtUSD(listing.brrrr.c_pre)} />
                <Row label="Auto-Sized Refi Loan (LTV)" value={`${fmtUSD(listing.brrrr.l_refi)} (${fmtPct(listing.brrrr.ltv_actual, 1)})`} />
                <Row label="Cash Returned at Refi" value={fmtUSD(listing.brrrr.cash_back)} />
                <Row label="Cash Left In Deal (CLID)" value={fmtUSD(listing.brrrr.clid)} bold />
                <Row label="Capital Recovered %" value={fmtPct(listing.brrrr.cap_recov_pct, 1)} />
                <Row label="Post-Refi Monthly Cash Flow" value={fmtSignedUSD(listing.brrrr.cf_mo)} accent={listing.brrrr.cf_mo >= 0 ? 'text-emerald-700' : 'text-rose-700'} />
                <Row label="Econ / Lender DSCR" value={`${fmtMult(listing.brrrr.dscr_econ)} / ${fmtMult(listing.brrrr.dscr_lender)}`} />
                <Row label="5-Year IRR (2% apprec)" value={fmtPct(listing.brrrr.irr_5yr, 1)} />
                <Row label="Unconstrained 75% LTV Check" value={listing.brrrr.unconstrained_75.status_badge} />
              </div>
            )}

            {/* Risk, Bayesian Shrinkage & Break-Even Card */}
            <div className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 space-y-2">
              <h4 className="text-xs font-bold uppercase tracking-wide text-slate-700">
                Monte Carlo Uncertainty & Break-Even Cushions ({activeScore ? `S_adj ${activeScore.s_adj.toFixed(1)}` : 'Diagnostic'})
              </h4>
              {listing.mc.flip && (
                <>
                  <Row label="Raw ARV → Bayesian Shrunk ARV" value={`${fmtUSD(listing.verified_arv ?? listing.prop.arv_estimate)} → ${fmtUSD(listing.mc.flip.arv_post_shrinkage)}`} />
                  <Row label="Flip P(Clear max($30k, 10% ARV))" value={fmtPct(listing.mc.flip.p_clear_hurdle, 1)} bold />
                  <Row label="Flip NFP P10 / P50 / P90" value={`${fmtUSD(listing.mc.flip.nfp_p10, true)} / ${fmtUSD(listing.mc.flip.nfp_p50, true)} / ${fmtUSD(listing.mc.flip.nfp_p90, true)}`} />
                  <Row label="Flip CVaR95 (Tail Loss Avg)" value={fmtUSD(listing.mc.flip.cvar95)} />
                </>
              )}
              {listing.mc.bh && (
                <Row label="BH Monthly CF P10 / Econ DSCR P10" value={`${fmtUSD(listing.mc.bh.cf_mo_p10)} / ${fmtMult(listing.mc.bh.dscr_econ_p10)}`} />
              )}
              <div className="mt-2 grid grid-cols-2 gap-2 border-t border-slate-200 pt-2.5 text-xs">
                <div>
                  <span className="text-slate-500">BE Flip ARV</span>
                  <p className="font-mono font-semibold text-slate-900">
                    {fmtUSD(listing.breakevens?.flip_be_arv)} ({fmtPct(listing.breakevens?.flip_be_arv_cushion_pct, 1)})
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">Rehab Headroom</span>
                  <p className="font-mono font-semibold text-slate-900">{fmtUSD(listing.breakevens?.flip_be_rehab_headroom)}</p>
                </div>
                <div>
                  <span className="text-slate-500">BE Monthly Rent</span>
                  <p className="font-mono font-semibold text-slate-900">
                    {fmtUSD(listing.breakevens?.bh_be_rent)} ({fmtPct(listing.breakevens?.bh_be_rent_cushion_pct, 1)})
                  </p>
                </div>
                <div>
                  <span className="text-slate-500">BE Perm Rate</span>
                  <p className="font-mono font-semibold text-slate-900">
                    {listing.breakevens?.bh_be_rate_pct ? fmtPct(listing.breakevens.bh_be_rate_pct, 2) : 'N/A (>25%)'}
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* Interactive Sensitivity & Verified Comp Lab */}
          <section className="rounded-xl border border-blue-200 bg-blue-50/40 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FlaskConical className="h-4 w-4 text-blue-700" />
                <h3 className="text-xs font-bold uppercase tracking-wide text-blue-950">
                  Live Sensitivity & Verified Comp Lab
                </h3>
              </div>
              {simLoading && <Loader2 className="h-4 w-4 animate-spin text-blue-700" />}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {[
                { key: 'base', label: 'Base' },
                { key: 'rep20', label: '+20% Repairs' },
                { key: 'arv10', label: '−10% ARV' },
                { key: 'rate150', label: '+1.5% Rates' },
                { key: 'hold30', label: '+30d Hold' },
                { key: 'cash', label: 'All-Cash' },
              ].map((p) => (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => applyPreset(p.key as 'base' | 'rep20' | 'arv10' | 'rate150' | 'hold30' | 'cash')}
                  className="h-8 rounded-md border border-blue-200 bg-white px-2.5 text-xs font-semibold text-blue-900 transition hover:bg-blue-100"
                >
                  {p.label}
                </button>
              ))}
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <label className="block text-xs">
                <span className="flex justify-between font-medium text-slate-700">
                  <span>Repair Shock</span>
                  <span className="font-mono">{repairShock > 0 ? `+${repairShock}%` : `${repairShock}%`}</span>
                </span>
                <input
                  type="range"
                  min={-20}
                  max={40}
                  step={5}
                  value={repairShock}
                  onChange={(e) => setRepairShock(Number(e.target.value))}
                  className="mt-1 w-full accent-slate-900"
                />
              </label>
              <label className="block text-xs">
                <span className="flex justify-between font-medium text-slate-700">
                  <span>ARV Shock</span>
                  <span className="font-mono">{arvShock > 0 ? `+${arvShock}%` : `${arvShock}%`}</span>
                </span>
                <input
                  type="range"
                  min={-20}
                  max={15}
                  step={2.5}
                  value={arvShock}
                  onChange={(e) => setArvShock(Number(e.target.value))}
                  className="mt-1 w-full accent-slate-900"
                />
              </label>
              <label className="block text-xs">
                <span className="flex justify-between font-medium text-slate-700">
                  <span>Rate Shock</span>
                  <span className="font-mono">{rateShockBps > 0 ? `+${rateShockBps}bp` : `${rateShockBps}bp`}</span>
                </span>
                <input
                  type="range"
                  min={-100}
                  max={250}
                  step={25}
                  value={rateShockBps}
                  onChange={(e) => setRateShockBps(Number(e.target.value))}
                  className="mt-1 w-full accent-slate-900"
                />
              </label>
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              <label className="block text-xs">
                <span className="font-medium text-slate-700">Verified ARV ($)</span>
                <input
                  type="number"
                  placeholder="Optional override"
                  value={verArvInput}
                  onChange={(e) => setVerArvInput(e.target.value)}
                  className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 font-mono text-xs"
                />
              </label>
              <label className="block text-xs">
                <span className="font-medium text-slate-700">Verified Rent ($/mo)</span>
                <input
                  type="number"
                  placeholder="Optional override"
                  value={verRentInput}
                  onChange={(e) => setVerRentInput(e.target.value)}
                  className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 font-mono text-xs"
                />
              </label>
              <label className="block text-xs">
                <span className="font-medium text-slate-700">Actual HOA ($/mo)</span>
                <input
                  type="number"
                  placeholder="Optional override"
                  value={hoaInput}
                  onChange={(e) => setHoaInput(e.target.value)}
                  className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 font-mono text-xs"
                />
              </label>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => void runSimulation()}
                disabled={simLoading}
                className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-slate-900 px-3 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <FlaskConical className="h-3.5 w-3.5" />
                Run Live Stress Test
              </button>
              <button
                type="button"
                onClick={() => void handleSaveOverrides()}
                disabled={savingOverrides}
                className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-blue-300 bg-white px-3 text-xs font-semibold text-blue-900 hover:bg-blue-100 disabled:opacity-60"
              >
                <Save className="h-3.5 w-3.5" />
                {savingOverrides ? 'Saving…' : 'Save Verified Comps & Re-Rank'}
              </button>
              {overrideStatus && <span className="text-xs font-medium text-emerald-700">{overrideStatus}</span>}
            </div>

            {simError && <p className="text-xs text-rose-700">{simError}</p>}

            {simResult && (
              <div className="overflow-hidden rounded-lg border border-blue-200 bg-white text-xs">
                <div className="flex items-center justify-between bg-slate-50 px-3 py-1.5 font-semibold text-slate-700">
                  <span>Base vs Stressed Comparison ({simResult.compute_ms} ms)</span>
                  {simResult.deltas.verdict_changed && (
                    <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                      VERDICT SHIFTED: {simResult.baseline.bucket} → {simResult.stressed.bucket}
                    </span>
                  )}
                </div>
                <div className="divide-y divide-slate-100 px-3">
                  <div className="grid grid-cols-4 py-1.5 font-semibold text-slate-500">
                    <span>Metric</span>
                    <span className="text-right">Base</span>
                    <span className="text-right">Stressed</span>
                    <span className="text-right">Delta</span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 font-mono tabular-nums">
                    <span className="font-sans text-slate-700">Flip NFP</span>
                    <span className="text-right">{fmtUSD(simResult.baseline.flip?.nfp)}</span>
                    <span className="text-right font-semibold">{fmtUSD(simResult.stressed.flip?.nfp)}</span>
                    <span className={`text-right ${(simResult.deltas.flip_nfp ?? 0) < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>
                      {fmtSignedUSD(simResult.deltas.flip_nfp)}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 font-mono tabular-nums">
                    <span className="font-sans text-slate-700">P(Clear)</span>
                    <span className="text-right">{fmtPct(simResult.baseline.mc.flip?.p_clear_hurdle, 1)}</span>
                    <span className="text-right font-semibold">{fmtPct(simResult.stressed.mc.flip?.p_clear_hurdle, 1)}</span>
                    <span className={`text-right ${(simResult.deltas.flip_p_clear_hurdle ?? 0) < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>
                      {simResult.deltas.flip_p_clear_hurdle !== null
                        ? `${simResult.deltas.flip_p_clear_hurdle >= 0 ? '+' : ''}${(simResult.deltas.flip_p_clear_hurdle * 100).toFixed(1)}pp`
                        : '—'}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 font-mono tabular-nums">
                    <span className="font-sans text-slate-700">BH CF / mo</span>
                    <span className="text-right">{fmtUSD(simResult.baseline.bh?.cf_mo)}</span>
                    <span className="text-right font-semibold">{fmtUSD(simResult.stressed.bh?.cf_mo)}</span>
                    <span className={`text-right ${(simResult.deltas.bh_cf_mo ?? 0) < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>
                      {fmtSignedUSD(simResult.deltas.bh_cf_mo)}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 font-mono tabular-nums">
                    <span className="font-sans text-slate-700">Verdict</span>
                    <span className="text-right font-sans">{simResult.baseline.bucket}</span>
                    <span className="text-right font-sans font-semibold">{simResult.stressed.bucket}</span>
                    <span className="text-right font-sans">{simResult.stressed.final_score.toFixed(1)}</span>
                  </div>
                </div>
              </div>
            )}
          </section>

          {/* Persistent Investor Notes */}
          <section className="space-y-2 rounded-xl border border-slate-200 p-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-700">Investor Notes (Postgres)</h3>
              {notesSavedAt && <span className="text-xs font-medium text-emerald-700">{notesSavedAt}</span>}
            </div>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => {
                setNotes(e.target.value)
                setNotesSavedAt(null)
              }}
              placeholder="e.g. Call listing agent about roof age, request contractor bid for kitchen..."
              className="w-full rounded-lg border border-slate-200 bg-slate-50/70 p-2.5 text-sm text-slate-900 focus:border-slate-400 focus:bg-white focus:outline-none"
            />
            <div className="flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => void handleSaveNotes()}
                disabled={savingNotes}
                className="inline-flex h-9 items-center gap-1.5 rounded-lg bg-slate-900 px-3 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <Save className="h-3.5 w-3.5" />
                {savingNotes ? 'Saving…' : 'Save Notes'}
              </button>
              <button
                type="button"
                onClick={() => void handleDelete()}
                disabled={deleting}
                className="inline-flex h-9 items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 text-xs font-medium text-rose-700 hover:bg-rose-50 disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Delete Listing
              </button>
            </div>
          </section>
        </div>
      </aside>
    </div>
  )
}
