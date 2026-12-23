import { Download, Loader2, RotateCcw, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { AppSettings, AssumptionsResponse } from '../types'

interface AssumptionsDrawerProps {
  open: boolean
  settings: AppSettings
  onClose: () => void
  onUpdateSettings: (patch: { levered?: boolean; enforce_zcta?: boolean; n_mc?: number }) => Promise<void>
  onResetDemo: () => Promise<void>
}

export function AssumptionsDrawer({
  open,
  settings,
  onClose,
  onUpdateSettings,
  onResetDemo,
}: AssumptionsDrawerProps) {
  const [data, setData] = useState<AssumptionsResponse | null>(null)
  const [busy, setBusy] = useState(false)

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
        className="flex h-full w-full max-w-lg flex-col bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Assumptions & Global Controls</h2>
            <p className="text-xs text-slate-500">Every number traces to a visible constant below.</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {/* Interactive Controls (persisted in Postgres) */}
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">Financing Mode</p>
                <p className="text-xs text-slate-500">Levered (bridge + perm debt) vs All-Cash basis.</p>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void toggle({ levered: !settings.levered })}
                className={`h-9 shrink-0 rounded-lg border px-3 text-xs font-semibold transition ${
                  settings.levered
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-emerald-300 bg-emerald-50 text-emerald-900'
                }`}
              >
                {settings.levered ? 'Levered' : 'All-Cash'}
              </button>
            </div>

            <div className="flex items-center justify-between gap-3 border-t border-slate-200 pt-3">
              <div>
                <p className="text-sm font-semibold text-slate-900">2026 Census ZCTA ZIP Gate</p>
                <p className="text-xs text-slate-500">
                  Strict quarantines PO-Box-only ZIPs. Soft applies a confidence penalty instead.
                </p>
              </div>
              <button
                type="button"
                disabled={busy}
                onClick={() => void toggle({ enforce_zcta: !settings.enforce_zcta })}
                className={`h-9 shrink-0 rounded-lg border px-3 text-xs font-semibold transition ${
                  settings.enforce_zcta
                    ? 'border-rose-300 bg-rose-50 text-rose-800'
                    : 'border-amber-300 bg-amber-50 text-amber-900'
                }`}
              >
                {settings.enforce_zcta ? 'Strict ZCTA' : 'Soft Warning'}
              </button>
            </div>
            {busy && (
              <div className="flex items-center gap-1.5 text-xs text-slate-500">
                <Loader2 className="h-3.5 w-3.5 animate-spin" /> Re-ranking inbox & saving to Postgres…
              </div>
            )}
          </div>

          {/* Visible Constants */}
          {data && (
            <div className="space-y-4 text-xs">
              <div className="rounded-xl border border-slate-200 p-4">
                <h3 className="mb-2 font-bold uppercase tracking-wide text-slate-700">Financing & Resale</h3>
                <div className="grid grid-cols-2 gap-y-1.5">
                  <span className="text-slate-500">Bridge LTC / Max ARV</span>
                  <span className="text-right font-mono">{data.constants.bridge.ltc_purchase_pct}% / {data.constants.bridge.max_arv_pct}%</span>
                  <span className="text-slate-500">Bridge Rate / Points / Fee</span>
                  <span className="text-right font-mono">{data.constants.bridge.interest_rate_pct}% / {data.constants.bridge.origination_pts_pct}% / ${data.constants.bridge.admin_fee}</span>
                  <span className="text-slate-500">Perm LTV / Rate / Term</span>
                  <span className="text-right font-mono">{data.constants.permanent_loan.max_ltv_pct}% / {data.constants.permanent_loan.interest_rate_pct}% / {data.constants.permanent_loan.term_months}mo</span>
                  <span className="text-slate-500">Resale Comm + Concessions</span>
                  <span className="text-right font-mono">{data.constants.flip_resale.agent_commission_pct}% + {data.constants.flip_resale.seller_concessions_pct}%</span>
                  <span className="text-slate-500">Bayesian Spread Prior</span>
                  <span className="text-right font-mono">μ={data.constants.flip_resale.bayesian_spread_prior_mean_pct}%, σ={data.constants.flip_resale.bayesian_spread_prior_sd_pct}%</span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 p-4">
                <h3 className="mb-2 font-bold uppercase tracking-wide text-slate-700">Rental Operating Expenses</h3>
                <div className="grid grid-cols-2 gap-y-1.5">
                  <span className="text-slate-500">Vacancy / Leasing</span>
                  <span className="text-right font-mono">{data.constants.rental_opex.vacancy_pct}% / {data.constants.rental_opex.leasing_gsr_pct}%</span>
                  <span className="text-slate-500">Property Mgmt (% EGI)</span>
                  <span className="text-right font-mono">{data.constants.rental_opex.property_mgmt_egi_pct}%</span>
                  <span className="text-slate-500">Maintenance / CapEx (% GSR)</span>
                  <span className="text-right font-mono">{data.constants.rental_opex.maintenance_gsr_pct}% / {data.constants.rental_opex.capex_gsr_pct}%</span>
                  <span className="text-slate-500">Imputed Attached HOA</span>
                  <span className="text-right font-mono">${data.constants.rental_opex.imputed_attached_hoa_mo}/mo</span>
                  <span className="text-slate-500">Old-Build $0 Rehab Floor</span>
                  <span className="text-right font-mono">${data.constants.rental_opex.zero_rehab_floor_psf}/sqft</span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 p-4 space-y-3">
                <h3 className="font-bold uppercase tracking-wide text-slate-700">Fixed IIA-Safe Scoring Anchors</h3>
                {(['flip', 'bh', 'brrrr'] as const).map((t) => (
                  <div key={t}>
                    <p className="mb-1 font-semibold text-slate-800 uppercase">{t === 'bh' ? 'Buy & Hold' : t}</p>
                    <div className="space-y-1">
                      {data.constants.scoring_anchors[t].map((a) => (
                        <div key={a.pillar} className="flex justify-between text-slate-600">
                          <span>{a.pillar}</span>
                          <span className="font-mono">[{a.lo}, {a.hi}] × {a.weight}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Actions */}
          <div className="flex flex-col gap-2 pt-2">
            <a
              href="/api/export.csv"
              className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              <Download className="h-4 w-4" />
              Export Ranked Deals (94-Column CSV)
            </a>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleReset()}
              className="inline-flex h-11 items-center justify-center gap-2 rounded-lg border border-rose-200 bg-rose-50/70 text-xs font-semibold text-rose-800 hover:bg-rose-100 disabled:opacity-60"
            >
              <RotateCcw className="h-4 w-4" />
              Reset Workspace to 30 Seed Listings
            </button>
          </div>
        </div>
      </aside>
    </div>
  )
}
