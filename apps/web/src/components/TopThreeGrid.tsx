import { AlertTriangle, ArrowRight, Star } from 'lucide-react'
import {
  dataTrustBarClass,
  dataTrustLabel,
  dataTrustTextClass,
  fmtMult,
  fmtPct,
  fmtUSD,
  topVerifyHint,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { RankedListing } from '../types'
import { InfoTip } from './InfoTip'

interface TopThreeGridProps {
  top3: RankedListing[]
  onInspect: (id: string) => void
  onToggleShortlist: (id: string, next: boolean) => void
}

function StrategyMetrics({ item }: { item: RankedListing }) {
  const track = item.best_track
  if (track === 'flip' && item.flip) {
    const pClear = item.mc.flip?.p_clear_hurdle ?? item.scores.flip?.p_clear_hurdle ?? null
    return (
      <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50/90 px-2 py-3 text-center">
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Profit</span>
            <InfoTip topic="net_profit" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.flip.nfp, true)}</p>
        </div>
        <div className="border-x border-slate-200/70 px-1">
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Margin</span>
            <InfoTip topic="margin_arv" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-blue-700">{fmtPct(item.flip.margin_arv, 1)}</p>
        </div>
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Odds</span>
            <InfoTip topic="odds_10pct" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtPct(pClear, 0)}</p>
        </div>
      </div>
    )
  }
  if (track === 'brrrr' && item.brrrr) {
    return (
      <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50/90 px-2 py-3 text-center">
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Cash Back</span>
            <InfoTip topic="cash_back" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-violet-700">{fmtPct(item.brrrr.cap_recov_pct, 0)}</p>
        </div>
        <div className="border-x border-slate-200/70 px-1">
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Cash In</p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.brrrr.clid, true)}</p>
        </div>
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Mo. CF</span>
            <InfoTip topic="mo_cf" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.brrrr.cf_mo)}</p>
        </div>
      </div>
    )
  }
  if (item.bh) {
    return (
      <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50/90 px-2 py-3 text-center">
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>Mo. CF</span>
            <InfoTip topic="mo_cf" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-emerald-700">{fmtUSD(item.bh.cf_mo)}</p>
        </div>
        <div className="border-x border-slate-200/70 px-1">
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>CoC</span>
            <InfoTip topic="coc" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtPct(item.bh.coc, 1)}</p>
        </div>
        <div>
          <p className="flex items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-500">
            <span>DSCR</span>
            <InfoTip topic="dscr" className="h-4 w-4" />
          </p>
          <p className="mt-0.5 tabular-nums text-sm font-bold text-slate-900">{fmtMult(item.bh.dscr_econ)}</p>
        </div>
      </div>
    )
  }
  return null
}

export function TopThreeGrid({ top3, onInspect, onToggleShortlist }: TopThreeGridProps) {
  if (top3.length === 0) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 text-center">
        <div className="mx-auto mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-slate-100">
          <AlertTriangle className="h-5 w-5 text-amber-600" />
        </div>
        <h2 className="text-base font-bold text-slate-900">No Deals Passed Today</h2>
        <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
          Nothing cleared every minimum safety check under your current settings. Check Watch below or adjust financing in Assumptions.
        </p>
      </section>
    )
  }

  return (
    <section aria-labelledby="top3-heading" className="space-y-3.5">
      <div>
        <h2 id="top3-heading" className="text-lg font-bold tracking-tight text-slate-900">
          Top {top3.length} to Walk First
        </h2>
        <p className="text-xs text-slate-500 sm:text-sm">
          Best strategy match for each house. Tap any <span className="font-semibold text-slate-700">i</span> icon for a quick explanation.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {top3.map((item) => {
          const conf = item.dq.confidence_C
          const confPct = Math.round(conf * 100)
          const trustWord = dataTrustLabel(conf)
          const verifyHint = item.conditional_pick ? topVerifyHint(item) : null
          const effArv = item.verified_arv ?? item.prop.arv_estimate
          const effRent = item.verified_rent ?? item.prop.rent_estimate_monthly

          return (
            <article
              key={item.id}
              className="flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-4 transition hover:border-slate-300 hover:shadow-sm sm:p-5"
            >
              <div className="cursor-pointer space-y-3.5" onClick={() => onInspect(item.id)}>
                {/* Rank + Strategy + Score */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex h-6 items-center rounded-md bg-slate-900 px-2 text-xs font-bold text-white tabular-nums">
                      #{item.eligible_rank ?? item.rank_overall}
                    </span>
                    <span
                      className={`inline-flex h-6 items-center rounded-md border px-2 text-[11px] font-semibold ${trackClasses(item.best_track)}`}
                    >
                      {trackLabel(item.best_track)}
                    </span>
                    {item.conditional_pick && (
                      <span className="inline-flex h-6 items-center gap-0.5 rounded-md border border-amber-200 bg-amber-50 pl-1.5 pr-1 text-[10px] font-semibold text-amber-800">
                        <AlertTriangle className="h-3 w-3" />
                        <span>Verify</span>
                        <InfoTip topic="conditional" className="h-4 w-4 text-amber-700 hover:bg-amber-100" />
                      </span>
                    )}
                  </div>
                  <div className="shrink-0 text-right">
                    <p className="tabular-nums text-2xl font-bold leading-none text-slate-900">
                      {item.final_score.toFixed(1)}
                    </p>
                    <p className="mt-0.5 flex items-center justify-end gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-400">
                      <span>Score</span>
                      <InfoTip topic="score" className="h-4 w-4" />
                    </p>
                  </div>
                </div>

                {/* Address */}
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="truncate text-base font-bold text-slate-900">{item.prop.address}</h3>
                    <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-medium text-slate-500">
                      {item.id}
                    </span>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    {item.prop.city}, {item.prop.state} · {item.prop.beds ?? '—'}bd/{item.prop.baths ?? '—'}ba ·{' '}
                    {item.prop.sqft ? `${Math.round(item.prop.sqft).toLocaleString()} sf` : '—'}
                  </p>
                </div>

                {/* Conditional single-line reminder */}
                {item.conditional_pick && (
                  <p className="rounded-lg border border-amber-200/80 bg-amber-50/80 px-2.5 py-1.5 text-[11px] leading-snug text-amber-950">
                    <strong>Check first:</strong> {verifyHint || 'verify flagged inputs before offering'}
                  </p>
                )}

                {/* 4 Core Inputs */}
                <div className="grid grid-cols-4 gap-1 border-y border-slate-100 py-2.5 text-center">
                  <div>
                    <p className="flex h-4 items-center justify-center text-[10px] font-medium uppercase tracking-wide text-slate-400">List</p>
                    <p className="mt-0.5 tabular-nums text-xs font-bold text-slate-900">
                      {fmtUSD(item.prop.list_price, true)}
                    </p>
                  </div>
                  <div className="border-l border-slate-100">
                    <p className="flex h-4 items-center justify-center text-[10px] font-medium uppercase tracking-wide text-slate-400">Rehab</p>
                    <p className="mt-0.5 tabular-nums text-xs font-bold text-slate-900">
                      {fmtUSD(item.prop.repair_estimate, true)}
                    </p>
                  </div>
                  <div className="border-l border-slate-100">
                    <p className="flex h-4 items-center justify-center gap-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-400">
                      <span>ARV</span>
                      <InfoTip topic="arv" className="h-4 w-4" />
                    </p>
                    <p className="mt-0.5 tabular-nums text-xs font-bold text-slate-900">
                      {fmtUSD(effArv, true)}
                    </p>
                  </div>
                  <div className="border-l border-slate-100">
                    <p className="flex h-4 items-center justify-center text-[10px] font-medium uppercase tracking-wide text-slate-400">Rent</p>
                    <p className="mt-0.5 tabular-nums text-xs font-bold text-slate-900">
                      {effRent ? fmtUSD(effRent) : '—'}
                    </p>
                  </div>
                </div>

                {/* 3 Strategy Return Numbers */}
                <StrategyMetrics item={item} />

                {/* Slim Data Trust Meter */}
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="flex items-center gap-0.5 font-medium text-slate-500">
                      <span>Data Trust</span>
                      <InfoTip topic="data_trust" className="h-4 w-4" />
                    </span>
                    <span className="tabular-nums">
                      <strong className="text-slate-900">{confPct}%</strong>{' '}
                      <span className={`font-semibold ${dataTrustTextClass(conf)}`}>· {trustWord}</span>
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all ${dataTrustBarClass(conf)}`}
                      style={{ width: `${Math.max(8, Math.min(100, confPct))}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* Clean 2-Button Action Row */}
              <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => onToggleShortlist(item.id, !item.is_shortlisted)}
                  className={`inline-flex h-11 shrink-0 items-center justify-center gap-1.5 rounded-xl border px-3.5 text-xs font-semibold transition ${
                    item.is_shortlisted
                      ? 'border-amber-300 bg-amber-50 text-amber-900 hover:bg-amber-100'
                      : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                  aria-label={item.is_shortlisted ? `Remove ${item.id} from shortlist` : `Shortlist ${item.id}`}
                >
                  <Star
                    className={`h-4 w-4 ${
                      item.is_shortlisted ? 'fill-amber-400 text-amber-500' : 'text-slate-400'
                    }`}
                  />
                  <span>{item.is_shortlisted ? 'Saved' : 'Save'}</span>
                </button>

                <button
                  type="button"
                  onClick={() => onInspect(item.id)}
                  className="inline-flex h-11 flex-1 items-center justify-center gap-1.5 rounded-xl bg-slate-900 px-3 text-xs font-semibold text-white transition hover:bg-slate-800"
                >
                  <span>Inspect Deal</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}
