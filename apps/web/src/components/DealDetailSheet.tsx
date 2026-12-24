import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  FlaskConical,
  Loader2,
  Save,
  Star,
  Trash2,
  X,
  XCircle,
  Zap,
} from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { api } from '../lib/api'
import {
  bucketClasses,
  cleanCounty,
  dataTrustLabel,
  dataTrustTextClass,
  fmtMult,
  fmtPct,
  fmtSignedUSD,
  fmtUSD,
  friendlyFlag,
  friendlyQuarantineReason,
  gateLabel,
  topVerifyHint,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { RankedListing, SimulateResponse, TrackType } from '../types'
import { InfoTip } from './InfoTip'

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

function Row({
  label,
  value,
  bold = false,
  accent = '',
  tip,
}: {
  label: string
  value: string
  bold?: boolean
  accent?: string
  tip?: React.ReactNode
}) {
  return (
    <div
      className={`flex items-center justify-between gap-3 py-1.5 text-xs sm:text-sm ${
        bold ? 'border-t border-slate-200 pt-2 font-bold' : ''
      }`}
    >
      <span className={`flex items-center gap-1 ${bold ? 'text-slate-900' : 'text-slate-600'}`}>
        <span>{label}</span>
        {tip}
      </span>
      <span className={`tabular-nums text-right ${bold ? 'text-slate-900' : 'text-slate-800'} ${accent}`}>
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
  const labRef = useRef<HTMLElement | null>(null)
  const resultsRef = useRef<HTMLDivElement | null>(null)
  const pendingScrollResults = useRef(false)

  const [strategyTab, setStrategyTab] = useState<TrackType>('bh')
  const [showFullBreakdown, setShowFullBreakdown] = useState(false)
  const [showCustomStress, setShowCustomStress] = useState(false)

  const [notes, setNotes] = useState('')
  const [savingNotes, setSavingNotes] = useState(false)
  const [notesSavedAt, setNotesSavedAt] = useState<string | null>(null)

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
    setShowFullBreakdown(false)
    setShowCustomStress(false)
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

  useEffect(() => {
    if (simResult && pendingScrollResults.current) {
      pendingScrollResults.current = false
      requestAnimationFrame(() => {
        resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      })
    }
  }, [simResult])

  if (!listing) return null

  const activeGate = listing.gates[strategyTab]
  const countyDisplay = cleanCounty(listing.market.county)
  const confPct = Math.round(listing.dq.confidence_C * 100)
  const effArv = listing.verified_arv ?? listing.prop.arv_estimate
  const effRent = listing.verified_rent ?? listing.prop.rent_estimate_monthly
  const verifyHint = listing.conditional_pick ? topVerifyHint(listing) : null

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
      setSimError(err instanceof Error ? err.message : 'Stress test failed')
    } finally {
      setSimLoading(false)
    }
  }

  function applyPreset(preset: 'base' | 'rep20' | 'arv10' | 'rate150' | 'cash') {
    const next = {
      repairShock: preset === 'rep20' ? 20 : 0,
      arvShock: preset === 'arv10' ? -10 : 0,
      rateShockBps: preset === 'rate150' ? 150 : 0,
      holdDelay: 0,
      simLevered: preset === 'cash' ? false : globalLevered,
    }
    setRepairShock(next.repairShock)
    setArvShock(next.arvShock)
    setRateShockBps(next.rateShockBps)
    setHoldDelay(next.holdDelay)
    setSimLevered(next.simLevered)
    void runSimulation(next)
  }

  function handleQuickStressRep20() {
    pendingScrollResults.current = true
    labRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    applyPreset('rep20')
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
      setOverrideStatus('Saved & re-ranked')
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

  const parsedFlags = listing.dq.flags.map((f) => friendlyFlag(f))

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/45" onClick={onClose}>
      <aside
        className="flex h-full w-full max-w-xl flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Compact Sticky Header (< 90px on mobile) */}
        <div className="border-b border-slate-200 bg-white px-4 py-3 sm:px-5">
          <div className="flex items-start justify-between gap-2.5">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="rounded bg-slate-900 px-2 py-0.5 text-[11px] font-bold text-white tabular-nums">
                  #{listing.rank_overall}
                </span>
                <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${trackClasses(listing.best_track || listing.diag_track)}`}>
                  {listing.best_track ? trackLabel(listing.best_track) : trackLabel(listing.diag_track)}
                </span>
                {listing.decision_bucket !== 'PASS' && (
                  <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${bucketClasses(listing.decision_bucket)}`}>
                    {listing.decision_bucket === 'QUARANTINED' ? 'BLOCKED' : listing.decision_bucket === 'REJECTED' ? 'SKIPPED' : 'WATCH'}
                  </span>
                )}
                {listing.conditional_pick && (
                  <span className="inline-flex items-center gap-0.5 rounded border border-amber-200 bg-amber-50 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                    <AlertTriangle className="h-3 w-3" /> Verify
                  </span>
                )}
              </div>
              <h2 className="mt-1 truncate text-base font-bold text-slate-900 sm:text-lg">
                {listing.prop.address}
              </h2>
              <p className="truncate text-xs text-slate-500">
                {listing.prop.city}, {listing.prop.state} {listing.prop.zip} · {listing.prop.beds ?? '—'}bd/
                {listing.prop.baths ?? '—'}ba ·{' '}
                {listing.prop.sqft ? `${Math.round(listing.prop.sqft).toLocaleString()} sf` : '—'}
              </p>
            </div>
            <div className="flex shrink-0 items-center gap-1.5">
              <button
                type="button"
                onClick={() => onToggleShortlist(listing.id, !listing.is_shortlisted)}
                className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border transition ${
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
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50"
                aria-label="Close detail"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Scrollable Body */}
        <div className="flex-1 space-y-5 overflow-y-auto px-4 py-4 sm:px-5 sm:py-5">
          {/* Snapshot + Quick Stress Action */}
          <div className="space-y-2.5">
            <div className="grid grid-cols-2 gap-2.5 rounded-2xl border border-slate-200/80 bg-slate-50/70 p-3 text-center sm:grid-cols-4">
              <div>
                <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  <span>Score</span>
                  <InfoTip topic="score" className="h-4 w-4" />
                </p>
                <p className="mt-0.5 tabular-nums text-lg font-bold leading-tight text-slate-900">
                  {listing.decision_bucket === 'PASS' ? listing.final_score.toFixed(1) : '—'}
                </p>
              </div>
              <div>
                <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  <span>Trust</span>
                  <InfoTip topic="data_trust" className="h-4 w-4" />
                </p>
                <p className="mt-0.5 tabular-nums text-sm font-bold leading-6 text-slate-900">
                  {confPct}%{' '}
                  <span className={`text-[11px] font-semibold ${dataTrustTextClass(listing.dq.confidence_C)}`}>
                    {dataTrustLabel(listing.dq.confidence_C)}
                  </span>
                </p>
              </div>
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">List / Rehab</p>
                <p className="mt-0.5 tabular-nums text-xs font-bold leading-6 text-slate-900 sm:text-sm">
                  {fmtUSD(listing.prop.list_price, true)} / {fmtUSD(listing.prop.repair_estimate, true)}
                </p>
              </div>
              <div>
                <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
                  <span>ARV / Rent</span>
                  <InfoTip topic="arv" className="h-4 w-4" />
                </p>
                <p className="mt-0.5 tabular-nums text-xs font-bold leading-6 text-slate-900 sm:text-sm">
                  {fmtUSD(effArv, true)} / {effRent ? fmtUSD(effRent) : '—'}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={handleQuickStressRep20}
                className="inline-flex h-10 flex-1 items-center justify-center gap-1.5 rounded-xl border border-blue-200 bg-blue-50 px-3 text-xs font-semibold text-blue-900 transition hover:bg-blue-100"
              >
                <Zap className="h-3.5 w-3.5 text-blue-700" />
                <span>Stress Test: +20% Repairs</span>
              </button>
              <InfoTip topic="stress_test" className="h-9 w-9 border border-slate-200 bg-white" />
            </div>
          </div>

          {/* Plain-English Summary & Things to Verify */}
          <section className="space-y-2.5 rounded-2xl border border-slate-200/80 bg-white p-4">
            <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">
              Why It Ranked Here
            </h3>
            {listing.conditional_pick && (
              <p className="rounded-xl border border-amber-200 bg-amber-50/90 px-3 py-2 text-xs text-amber-950">
                <strong>Check first:</strong> {verifyHint || 'confirm flagged inputs before making an offer'}
              </p>
            )}
            <p className="text-sm leading-relaxed text-slate-800">{listing.rank_explanation}</p>

            {listing.dq.quarantine_reasons.length > 0 && (
              <div className="space-y-1 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2.5 text-xs text-rose-900">
                <p className="font-bold">Why this listing was held back:</p>
                <ul className="list-disc space-y-0.5 pl-4">
                  {listing.dq.quarantine_reasons.map((r) => (
                    <li key={r}>{friendlyQuarantineReason(r)}</li>
                  ))}
                </ul>
              </div>
            )}

            {parsedFlags.length > 0 && (
              <div className="space-y-1.5 pt-1">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                  Things to Verify
                </p>
                <ul className="space-y-1.5">
                  {parsedFlags.map((f, idx) => (
                    <li
                      key={`${f.code}-${idx}`}
                      className="flex items-start gap-2 rounded-xl border border-amber-200/70 bg-amber-50/60 px-3 py-2 text-xs text-amber-950"
                    >
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
                      <span>{f.desc}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          {/* 3-Strategy Key Returns + Collapsible Full Breakdown */}
          <section className="space-y-3">
            <div className="flex gap-1 rounded-xl bg-slate-100 p-1">
              {(['bh', 'flip', 'brrrr'] as TrackType[]).map((t) => {
                const passed = listing.gates[t]?.passed
                const active = strategyTab === t
                return (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setStrategyTab(t)}
                    className={`flex h-9 flex-1 items-center justify-center gap-1 rounded-lg text-xs font-semibold transition ${
                      active ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    <span>{trackLabel(t)}</span>
                    {passed !== undefined &&
                      (passed ? (
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                      ) : (
                        <XCircle className="h-3.5 w-3.5 text-rose-500" />
                      ))}
                  </button>
                )
              })}
            </div>

            {strategyTab === 'bh' && listing.bh && (
              <div className="rounded-2xl border border-slate-200/90 bg-white p-4">
                <h4 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                  Key Returns · Buy & Hold
                </h4>
                <Row
                  label="Monthly Cash Flow"
                  value={fmtSignedUSD(listing.bh.cf_mo)}
                  bold
                  accent={listing.bh.cf_mo >= 0 ? 'text-emerald-700' : 'text-rose-700'}
                  tip={<InfoTip topic="mo_cf" />}
                />
                <Row label="Cash-on-Cash Return" value={fmtPct(listing.bh.coc, 1)} tip={<InfoTip topic="coc" />} />
                <Row label="Debt Coverage (DSCR)" value={fmtMult(listing.bh.dscr_econ)} tip={<InfoTip topic="dscr" />} />
                <Row label="Cash Needed Upfront" value={fmtUSD(listing.bh.e0)} />
                <Row label={`Local Tax (${countyDisplay})`} value={fmtPct(listing.tax_rate_used, 2)} />
              </div>
            )}

            {strategyTab === 'flip' && listing.flip && (
              <div className="rounded-2xl border border-slate-200/90 bg-white p-4">
                <h4 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                  Key Returns · Flip
                </h4>
                <Row
                  label="Est. Net Profit"
                  value={fmtSignedUSD(listing.flip.nfp)}
                  bold
                  accent={listing.flip.nfp >= 0 ? 'text-emerald-700' : 'text-rose-700'}
                  tip={<InfoTip topic="net_profit" />}
                />
                <Row label="Profit Margin (% of ARV)" value={fmtPct(listing.flip.margin_arv, 1)} tip={<InfoTip topic="margin_arv" />} />
                {listing.mc.flip && (
                  <Row
                    label="Conservative ARV"
                    value={fmtUSD(listing.mc.flip.arv_post_shrinkage)}
                    tip={<InfoTip topic="adjusted_arv" />}
                  />
                )}
                <Row label="Max Offer (MAO)" value={fmtUSD(listing.flip.mao)} tip={<InfoTip topic="mao" />} />
                <Row label="Peak Cash Needed" value={fmtUSD(listing.flip.peak_cash)} />
              </div>
            )}

            {strategyTab === 'brrrr' && listing.brrrr && (
              <div className="rounded-2xl border border-slate-200/90 bg-white p-4">
                <h4 className="mb-1.5 text-xs font-bold uppercase tracking-wide text-slate-500">
                  Key Returns · BRRRR
                </h4>
                <Row
                  label="Cash Recovered at Refi"
                  value={fmtPct(listing.brrrr.cap_recov_pct, 0)}
                  bold
                  accent="text-violet-700"
                  tip={<InfoTip topic="cash_back" />}
                />
                <Row label="Cash Left In Deal" value={fmtUSD(listing.brrrr.clid)} />
                <Row
                  label="Post-Refi Monthly Cash Flow"
                  value={fmtSignedUSD(listing.brrrr.cf_mo)}
                  accent={listing.brrrr.cf_mo >= 0 ? 'text-emerald-700' : 'text-rose-700'}
                  tip={<InfoTip topic="mo_cf" />}
                />
                <Row label="Debt Coverage (DSCR)" value={fmtMult(listing.brrrr.dscr_econ)} tip={<InfoTip topic="dscr" />} />
              </div>
            )}

            {/* Collapsible Safety Checks + Full Cost Breakdown + Break-Even Cushions */}
            <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-slate-50/50">
              <button
                type="button"
                onClick={() => setShowFullBreakdown((prev) => !prev)}
                aria-expanded={showFullBreakdown}
                className="flex h-11 w-full items-center justify-between px-4 text-xs font-semibold text-slate-700 transition hover:bg-slate-100/70"
              >
                <span>
                  {showFullBreakdown ? 'Hide full breakdown & safety checks' : 'Show full breakdown & safety checks'}
                </span>
                {showFullBreakdown ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              </button>

              {showFullBreakdown && (
                <div className="space-y-4 border-t border-slate-200/70 bg-white p-4">
                  {activeGate && (
                    <div>
                      <div className="mb-2 flex items-center justify-between">
                        <h5 className="text-xs font-bold uppercase tracking-wide text-slate-500">
                          Safety Checks ({trackLabel(strategyTab)})
                        </h5>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                            activeGate.passed ? 'bg-emerald-100 text-emerald-800' : 'bg-rose-100 text-rose-800'
                          }`}
                        >
                          {activeGate.passed ? 'Passed All' : 'Missed Check'}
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

                  {strategyTab === 'flip' && listing.flip && (
                    <div className="border-t border-slate-100 pt-3">
                      <h5 className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-500">
                        Flip Cost Details ({countyDisplay}: {fmtPct(listing.tax_rate_used, 2)})
                      </h5>
                      <Row label="Purchase Price" value={fmtUSD(listing.flip.p)} />
                      <Row label={`Rehab + Contingency (${fmtPct(listing.flip.c_cont, 1)})`} value={fmtUSD(listing.flip.r_tot)} />
                      <Row label="Buy Closing Costs" value={fmtUSD(listing.flip.c_buy)} />
                      <Row label={`Holding Costs (${Math.round(listing.flip.d_hold)} days)`} value={fmtUSD(listing.flip.c_nd)} />
                      <Row label={`HOA Used${listing.flip.hoa_imputed ? ' (est.)' : ''}`} value={`${fmtUSD(listing.flip.hoa_mo)}/mo`} />
                      <Row label="Selling & Transfer Costs" value={fmtUSD(listing.flip.c_sell)} />
                    </div>
                  )}

                  {strategyTab === 'bh' && listing.bh && (
                    <div className="border-t border-slate-100 pt-3">
                      <h5 className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-500">
                        Rental Income & Costs
                      </h5>
                      <Row label="Annual Rent" value={fmtUSD(listing.bh.opex.gsr)} />
                      <Row label="After Vacancy (7%)" value={fmtUSD(listing.bh.opex.egi)} />
                      <Row label="Operating Expenses" value={`-${fmtUSD(listing.bh.opex.total_opex_econ)}`} />
                      <Row label={`HOA Used${listing.hoa_imputed ? ' (est.)' : ''}`} value={`${fmtUSD(listing.hoa_used)}/mo`} />
                      <Row label="Annual Loan Payments" value={`-${fmtUSD(listing.bh.ads)}`} />
                      <Row label="Cap Rate (All-In)" value={fmtPct(listing.bh.cap_all_in, 2)} />
                      <Row label="5-Year Levered IRR" value={fmtPct(listing.bh.irr_5yr, 1)} />
                    </div>
                  )}

                  {strategyTab === 'brrrr' && listing.brrrr && (
                    <div className="border-t border-slate-100 pt-3">
                      <h5 className="mb-1 text-xs font-bold uppercase tracking-wide text-slate-500">
                        Refinance Details
                      </h5>
                      <Row label="All-In Pre-Refi Cost" value={fmtUSD(listing.brrrr.c_pre)} />
                      <Row label="Sized Refi Loan" value={`${fmtUSD(listing.brrrr.l_refi)} (${fmtPct(listing.brrrr.ltv_actual, 1)})`} />
                      <Row label="Cash Returned" value={fmtUSD(listing.brrrr.cash_back)} />
                      <Row label="5-Year IRR" value={fmtPct(listing.brrrr.irr_5yr, 1)} />
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-3 border-t border-slate-100 pt-3 text-xs">
                    <div>
                      <span className="text-slate-500">Break-Even Flip ARV</span>
                      <p className="font-semibold tabular-nums text-slate-900">
                        {fmtUSD(listing.breakevens?.flip_be_arv)} ({fmtPct(listing.breakevens?.flip_be_arv_cushion_pct, 1)})
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Rehab Cushion</span>
                      <p className="font-semibold tabular-nums text-slate-900">
                        {fmtUSD(listing.breakevens?.flip_be_rehab_headroom)}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Break-Even Rent</span>
                      <p className="font-semibold tabular-nums text-slate-900">
                        {fmtUSD(listing.breakevens?.bh_be_rent)} ({fmtPct(listing.breakevens?.bh_be_rent_cushion_pct, 1)})
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-500">Break-Even Rate</span>
                      <p className="font-semibold tabular-nums text-slate-900">
                        {listing.breakevens?.bh_be_rate_pct ? fmtPct(listing.breakevens.bh_be_rate_pct, 2) : 'N/A (>25%)'}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* Clean Live Stress Test */}
          <section
            ref={labRef}
            id="sensitivity-lab"
            className="scroll-mt-4 space-y-3 rounded-2xl border border-blue-200/80 bg-blue-50/40 p-4"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-1.5">
                <FlaskConical className="h-4 w-4 text-blue-700" />
                <h3 className="text-xs font-bold uppercase tracking-wide text-blue-950">
                  Live Stress Test
                </h3>
                <InfoTip topic="stress_test" className="text-blue-700 hover:bg-blue-100" />
              </div>
              {simLoading && <Loader2 className="h-4 w-4 animate-spin text-blue-700" />}
            </div>

            <div className="flex flex-wrap gap-1.5">
              {[
                { key: 'base', label: 'Base' },
                { key: 'rep20', label: '+20% Repairs' },
                { key: 'arv10', label: '−10% ARV' },
                { key: 'rate150', label: '+1.5% Rates' },
                { key: 'cash', label: 'All-Cash' },
              ].map((p) => (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => applyPreset(p.key as 'base' | 'rep20' | 'arv10' | 'rate150' | 'cash')}
                  className="h-9 rounded-xl border border-blue-200 bg-white px-3 text-xs font-semibold text-blue-900 transition hover:bg-blue-100"
                >
                  {p.label}
                </button>
              ))}
            </div>

            {simError && <p className="text-xs text-rose-700">{simError}</p>}

            {simResult && (
              <div ref={resultsRef} className="overflow-hidden rounded-xl border border-blue-200 bg-white text-xs">
                <div className="flex flex-wrap items-center justify-between gap-1 bg-slate-50 px-3 py-2 font-semibold text-slate-700">
                  <span>Base vs Stressed</span>
                  {simResult.deltas.verdict_changed && (
                    <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-900">
                      Status changed: {simResult.baseline.bucket} → {simResult.stressed.bucket}
                    </span>
                  )}
                </div>
                <div className="divide-y divide-slate-100 px-3">
                  <div className="grid grid-cols-4 py-1.5 font-semibold text-slate-400">
                    <span>Metric</span>
                    <span className="text-right">Base</span>
                    <span className="text-right">Stressed</span>
                    <span className="text-right">Change</span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 tabular-nums">
                    <span className="text-slate-700">Flip Profit</span>
                    <span className="text-right">{fmtUSD(simResult.baseline.flip?.nfp)}</span>
                    <span className="text-right font-semibold">{fmtUSD(simResult.stressed.flip?.nfp)}</span>
                    <span className={`text-right font-medium ${(simResult.deltas.flip_nfp ?? 0) < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>
                      {fmtSignedUSD(simResult.deltas.flip_nfp)}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5 tabular-nums">
                    <span className="text-slate-700">Cash Flow</span>
                    <span className="text-right">{fmtUSD(simResult.baseline.bh?.cf_mo)}</span>
                    <span className="text-right font-semibold">{fmtUSD(simResult.stressed.bh?.cf_mo)}</span>
                    <span className={`text-right font-medium ${(simResult.deltas.bh_cf_mo ?? 0) < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>
                      {fmtSignedUSD(simResult.deltas.bh_cf_mo)}
                    </span>
                  </div>
                  <div className="grid grid-cols-4 py-1.5">
                    <span className="text-slate-700">Status</span>
                    <span className="text-right">{simResult.baseline.bucket}</span>
                    <span className="text-right font-semibold">{simResult.stressed.bucket}</span>
                    <span className="text-right tabular-nums text-slate-600">
                      {simResult.stressed.final_score.toFixed(1)}
                    </span>
                  </div>
                </div>
              </div>
            )}

            {/* Collapsible Custom Sliders & Verified Comps */}
            <div className="overflow-hidden rounded-xl border border-blue-200/70 bg-white/80">
              <button
                type="button"
                onClick={() => setShowCustomStress((prev) => !prev)}
                aria-expanded={showCustomStress}
                className="flex h-10 w-full items-center justify-between px-3 text-xs font-semibold text-blue-900 hover:bg-blue-50"
              >
                <span>Custom adjustments & verified comps</span>
                {showCustomStress ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
              </button>

              {showCustomStress && (
                <div className="space-y-3 border-t border-blue-100 p-3">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <label className="block text-xs">
                      <span className="flex justify-between font-medium text-slate-700">
                        <span>Rehab</span>
                        <span className="tabular-nums">{repairShock > 0 ? `+${repairShock}%` : `${repairShock}%`}</span>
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
                        <span>ARV</span>
                        <span className="tabular-nums">{arvShock > 0 ? `+${arvShock}%` : `${arvShock}%`}</span>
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
                        <span>Rate</span>
                        <span className="tabular-nums">{rateShockBps > 0 ? `+${(rateShockBps / 100).toFixed(2)}%` : `${(rateShockBps / 100).toFixed(2)}%`}</span>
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
                        placeholder="Optional"
                        value={verArvInput}
                        onChange={(e) => setVerArvInput(e.target.value)}
                        className="mt-1 h-10 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                      />
                    </label>
                    <label className="block text-xs">
                      <span className="font-medium text-slate-700">Verified Rent ($)</span>
                      <input
                        type="number"
                        placeholder="Optional"
                        value={verRentInput}
                        onChange={(e) => setVerRentInput(e.target.value)}
                        className="mt-1 h-10 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                      />
                    </label>
                    <label className="block text-xs">
                      <span className="font-medium text-slate-700">Actual HOA ($/mo)</span>
                      <input
                        type="number"
                        placeholder="Optional"
                        value={hoaInput}
                        onChange={(e) => setHoaInput(e.target.value)}
                        className="mt-1 h-10 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
                      />
                    </label>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void runSimulation()}
                      disabled={simLoading}
                      className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
                    >
                      Run Test
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleSaveOverrides()}
                      disabled={savingOverrides}
                      className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-blue-300 bg-white px-3.5 text-xs font-semibold text-blue-900 hover:bg-blue-50 disabled:opacity-60"
                    >
                      {savingOverrides ? 'Saving…' : 'Save & Re-Rank'}
                    </button>
                    {overrideStatus && <span className="text-xs font-medium text-emerald-700">{overrideStatus}</span>}
                  </div>
                </div>
              )}
            </div>
          </section>

          {/* Investor Notes */}
          <section className="space-y-2 rounded-2xl border border-slate-200/80 p-4">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Your Notes</h3>
              {notesSavedAt && <span className="text-xs font-semibold text-emerald-700">{notesSavedAt}</span>}
            </div>
            <textarea
              rows={3}
              value={notes}
              onChange={(e) => {
                setNotes(e.target.value)
                setNotesSavedAt(null)
              }}
              placeholder="e.g. Call agent about roof age, confirm HOA dues…"
              className="w-full rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-sm text-slate-900 focus:border-slate-400 focus:bg-white focus:outline-none"
            />
            <div className="flex items-center justify-between gap-2">
              <button
                type="button"
                onClick={() => void handleSaveNotes()}
                disabled={savingNotes}
                className="inline-flex h-10 items-center gap-1.5 rounded-xl bg-slate-900 px-4 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                <Save className="h-3.5 w-3.5" />
                {savingNotes ? 'Saving…' : 'Save Notes'}
              </button>
              <button
                type="button"
                onClick={() => void handleDelete()}
                disabled={deleting}
                className="inline-flex h-10 items-center gap-1.5 rounded-xl px-3 text-xs font-medium text-rose-600 hover:bg-rose-50 disabled:opacity-60"
              >
                <Trash2 className="h-3.5 w-3.5" />
                Remove
              </button>
            </div>
          </section>
        </div>
      </aside>
    </div>
  )
}
