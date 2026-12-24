import { ChevronDown, ChevronUp, Download, Loader2, RotateCcw, ShieldCheck, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { AppSettings, AssumptionsResponse } from '../types'

interface AssumptionsDrawerProps {
  open: boolean
  settings: AppSettings
  onClose: () => void
  onUpdateSettings: (patch: { levered?: boolean; enforce_zcta?: boolean; n_mc?: number }) => Promise<void>
  onResetDemo: () => Promise<void>
  onOpenMethodology: () => void
}

function fmtNum(v: number): string {
  return String(Number(v.toFixed(2)))
}

export function AssumptionsDrawer({
  open,
  settings,
  onClose,
  onUpdateSettings,
  onResetDemo,
  onOpenMethodology,
}: AssumptionsDrawerProps) {
  const [data, setData] = useState<AssumptionsResponse | null>(null)
  const [busy, setBusy] = useState(false)
  const [showAnchors, setShowAnchors] = useState(false)

  useEffect(() => {
    if (!open) return
    void api.getAssumptions().then(setData).catch(() => {})
  }, [open])

  if (!open) return null

  async function toggle(patch: { levered?: boolean; enforce_zcta?: boolean }) {
    setBusy(true)
    try {
      await onUpdateSettings(patch)
    } finally {
      setBusy(false)
    }
  }

  async function handleReset() {
    setBusy(true)
    try {
      await onResetDemo()
      onClose()
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-900/40" onClick={onClose}>
      <aside
        className="flex h-full w-full max-w-md flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Assumptions & Settings</h2>
            <p className="text-xs text-slate-500">Defaults used across every ranking.</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close assumptions"
            className="flex h-9 w-9 items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {/* Primary Toggles */}
          <div className="space-y-3 rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">Financing Mode</p>
                <p className="text-xs text-slate-500">Loan-financed vs. all-cash purchases.</p>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void toggle({ levered: !settings.levered })}
                className={`h-9 shrink-0 rounded-xl border px-3 text-xs font-semibold transition ${
                  settings.levered
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-emerald-300 bg-emerald-50 text-emerald-900'
                }`}
              >
                {settings.levered ? 'Levered' : 'All-Cash'}
              </button>
            </div>

            <div className="flex items-center justify-between gap-3 border-t border-slate-200/80 pt-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">Residential ZIP Filter</p>
                <p className="text-xs text-slate-500">Hold back PO-Box-only ZIPs automatically.</p>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void toggle({ enforce_zcta: !settings.enforce_zcta })}
                className={`h-9 shrink-0 rounded-xl border px-3 text-xs font-semibold transition ${
                  settings.enforce_zcta
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-amber-300 bg-amber-50 text-amber-900'
                }`}
              >
                {settings.enforce_zcta ? 'Strict' : 'Soft Warning'}
              </button>
            </div>

            {busy && (
              <div className="flex items-center gap-1.5 text-xs text-slate-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Updating rankings…
              </div>
            )}
          </div>

          {/* Clean Readable Constants */}
          {data && (
            <div className="space-y-3 text-xs">
              <div className="rounded-2xl border border-slate-200/80 p-4">
                <h3 className="mb-2 font-bold uppercase tracking-wide text-slate-500">
                  Financing & Resale
                </h3>
                <div className="grid grid-cols-2 gap-y-1.5 tabular-nums">
                  <span className="text-slate-500">Bridge Loan LTC / Max ARV</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.bridge.ltc_purchase_pct)}% / {fmtNum(data.constants.bridge.max_arv_pct)}%
                  </span>
                  <span className="text-slate-500">Bridge Rate / Points</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.bridge.interest_rate_pct)}% / {fmtNum(data.constants.bridge.origination_pts_pct)}%
                  </span>
                  <span className="text-slate-500">Rental Loan LTV / Rate</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.permanent_loan.max_ltv_pct)}% / {fmtNum(data.constants.permanent_loan.interest_rate_pct)}%
                  </span>
                  <span className="text-slate-500">Resale Comm + Concessions</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.flip_resale.agent_commission_pct)}% + {fmtNum(data.constants.flip_resale.seller_concessions_pct)}%
                  </span>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200/80 p-4">
                <h3 className="mb-2 font-bold uppercase tracking-wide text-slate-500">
                  Rental Expenses
                </h3>
                <div className="grid grid-cols-2 gap-y-1.5 tabular-nums">
                  <span className="text-slate-500">Vacancy / Leasing</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.rental_opex.vacancy_pct)}% / {fmtNum(data.constants.rental_opex.leasing_gsr_pct)}%
                  </span>
                  <span className="text-slate-500">Property Mgmt</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.rental_opex.property_mgmt_egi_pct)}%
                  </span>
                  <span className="text-slate-500">Maintenance / CapEx</span>
                  <span className="text-right font-medium text-slate-900">
                    {fmtNum(data.constants.rental_opex.maintenance_gsr_pct)}% / {fmtNum(data.constants.rental_opex.capex_gsr_pct)}%
                  </span>
                  <span className="text-slate-500">Missing Townhome HOA</span>
                  <span className="text-right font-medium text-slate-900">
                    ${fmtNum(data.constants.rental_opex.imputed_attached_hoa_mo)}/mo
                  </span>
                </div>
              </div>

              {/* Collapsed Scoring Anchors */}
              <div className="overflow-hidden rounded-2xl border border-slate-200/80">
                <button
                  type="button"
                  onClick={() => setShowAnchors((prev) => !prev)}
                  aria-expanded={showAnchors}
                  className="flex h-11 w-full items-center justify-between px-4 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <span>Ranking Weights & Anchors</span>
                  {showAnchors ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                </button>
                {showAnchors && (
                  <div className="space-y-3 border-t border-slate-100 p-4">
                    {(['flip', 'bh', 'brrrr'] as const).map((t) => (
                      <div key={t}>
                        <p className="mb-1 font-semibold uppercase text-slate-700">
                          {t === 'bh' ? 'Buy & Hold' : t}
                        </p>
                        <div className="space-y-1">
                          {data.constants.scoring_anchors[t].map((a) => (
                            <div key={a.pillar} className="flex justify-between text-slate-600 tabular-nums">
                              <span>{a.pillar}</span>
                              <span>
                                [{a.lo}, {a.hi}] × {a.weight}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex flex-col gap-2 pt-1">
            <button
              type="button"
              onClick={onOpenMethodology}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 text-xs font-semibold text-emerald-900 hover:bg-emerald-100"
            >
              <ShieldCheck className="h-4 w-4 text-emerald-600" />
              Why Trust DealLens?
            </button>
            <a
              href="/api/export.csv"
              className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              <Download className="h-4 w-4" />
              Export CSV
            </a>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleReset()}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-rose-200 bg-white text-xs font-semibold text-rose-700 hover:bg-rose-50 disabled:opacity-60"
            >
              <RotateCcw className="h-4 w-4" />
              Reset Demo Listings
            </button>
          </div>
        </div>
      </aside>
    </div>
  )
}
