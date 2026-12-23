import { AlertTriangle, ArrowRight, CheckSquare, Square, Star } from 'lucide-react'
import { fmtMult, fmtPct, fmtUSD, trackClasses, trackLabel } from '../lib/format'
import type { RankedListing } from '../types'

interface TopThreeGridProps {
  top3: RankedListing[]
  compareIds: string[]
  onInspect: (id: string) => void
  onToggleShortlist: (id: string, next: boolean) => void
  onToggleCompare: (id: string) => void
}

function StrategyMetrics({ item }: { item: RankedListing }) {
  const track = item.best_track
  if (track === 'flip' && item.flip) {
    const pClear = item.mc.flip?.p_clear_hurdle ?? item.scores.flip?.p_clear_hurdle ?? null
    return (
      <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-center">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Net Profit</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.flip.nfp, true)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Margin/ARV</p>
          <p className="tabular-nums text-sm font-bold text-blue-700">{fmtPct(item.flip.margin_arv, 1)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">P(Clear)</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtPct(pClear, 0)}</p>
        </div>
      </div>
    )
  }
  if (track === 'brrrr' && item.brrrr) {
    return (
      <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-center">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Cap Recov</p>
          <p className="tabular-nums text-sm font-bold text-violet-700">{fmtPct(item.brrrr.cap_recov_pct, 0)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Cash In</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.brrrr.clid, true)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Mo. CF</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtUSD(item.brrrr.cf_mo)}</p>
        </div>
      </div>
    )
  }
  if (item.bh) {
    return (
      <div className="grid grid-cols-3 gap-2 rounded-lg bg-slate-50 p-2.5 text-center">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Mo. CF</p>
          <p className="tabular-nums text-sm font-bold text-emerald-700">{fmtUSD(item.bh.cf_mo)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">CoC</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtPct(item.bh.coc, 1)}</p>
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-wide text-slate-500">Econ DSCR</p>
          <p className="tabular-nums text-sm font-bold text-slate-900">{fmtMult(item.bh.dscr_econ)}</p>
        </div>
      </div>
    )
  }
  return null
}

export function TopThreeGrid({
  top3,
  compareIds,
  onInspect,
  onToggleShortlist,
  onToggleCompare,
}: TopThreeGridProps) {
  if (top3.length === 0) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-xs">
        <div className="mx-auto mb-2 flex h-10 w-10 items-center justify-center rounded-full bg-slate-100">
          <AlertTriangle className="h-5 w-5 text-amber-600" />
        </div>
        <h2 className="text-base font-bold text-slate-900">Empty Inbox Honesty: 0 Deals Passed</h2>
        <p className="mx-auto mt-1 max-w-xl text-sm text-slate-600">
          No property cleared our non-compensatory Stage-1 underwriting gates under the current
          assumptions. Inspect the Watchlist below, adjust financing in Assumptions, or switch to
          Soft ZIP warning if synthetic PO-Box ZIPs are blocking review.
        </p>
      </section>
    )
  }

  return (
    <section aria-labelledby="top3-heading" className="space-y-3">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 id="top3-heading" className="text-lg font-bold tracking-tight text-slate-900">
            Your Top {top3.length} to Inspect First
          </h2>
          <p className="text-xs text-slate-500 sm:text-sm">
            Ranked strictly by strategy-specific fixed anchors × data confidence. Click any card for the full audit & stress test.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {top3.map((item) => {
          const isCompared = compareIds.includes(item.id)
          const conf = item.dq.confidence_C
          const confPct = Math.round(conf * 100)
          return (
            <article
              key={item.id}
              className="group relative flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-slate-300 hover:shadow-md sm:p-5"
            >
              <div className="space-y-3">
                {/* Top Rank + Strategy + Score */}
                <div className="flex items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex h-7 items-center rounded-md bg-slate-900 px-2 text-xs font-bold text-white tabular-nums">
                      #{item.eligible_rank ?? item.rank_overall}
                    </span>
                    <span
                      className={`inline-flex h-7 items-center rounded-md border px-2 text-xs font-semibold ${trackClasses(item.best_track)}`}
                    >
                      {trackLabel(item.best_track)}
                    </span>
                    {item.conditional_pick && (
                      <span className="inline-flex h-7 items-center gap-1 rounded-md border border-amber-200 bg-amber-50 px-2 text-[11px] font-semibold text-amber-800">
                        <AlertTriangle className="h-3 w-3" />
                        CONDITIONAL
                      </span>
                    )}
                  </div>
                  <div className="text-right shrink-0">
                    <p className="tabular-nums text-2xl font-bold leading-none text-slate-900">
                      {item.final_score.toFixed(1)}
                    </p>
                    <p className="mt-0.5 text-[10px] font-medium uppercase tracking-wide text-slate-400">
                      Score / 100
                    </p>
                  </div>
                </div>

                {/* Property Title */}
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-medium text-slate-600">
                      {item.id}
                    </span>
                    <span className="text-xs text-slate-500">
                      {item.prop.property_type} · {item.prop.beds ?? '—'}bd/{item.prop.baths ?? '—'}ba ·{' '}
                      {item.prop.sqft ? `${Math.round(item.prop.sqft).toLocaleString()} sf` : '—'}
                    </span>
                  </div>
                  <h3 className="mt-1 truncate text-base font-bold text-slate-900">
                    {item.prop.address}
                  </h3>
                  <p className="text-xs text-slate-500">
                    {item.prop.city}, {item.prop.state} {item.prop.zip} · List{' '}
                    <span className="tabular-nums font-semibold text-slate-700">
                      {fmtUSD(item.prop.list_price)}
                    </span>{' '}
                    · ARV{' '}
                    <span className="tabular-nums font-semibold text-slate-700">
                      {fmtUSD(item.verified_arv ?? item.prop.arv_estimate)}
                    </span>
                  </p>
                </div>

                {/* 3 Key Metrics */}
                <StrategyMetrics item={item} />

                {/* Confidence Meter */}
                <div className="space-y-1">
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-medium text-slate-600">
                      Data Confidence <span className="font-mono font-semibold text-slate-900">C = {conf.toFixed(2)}</span>
                    </span>
                    <span className="tabular-nums text-slate-500">γ = {item.dq.gamma.toFixed(3)}</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all ${
                        conf >= 0.8 ? 'bg-emerald-500' : conf >= 0.7 ? 'bg-amber-500' : 'bg-rose-500'
                      }`}
                      style={{ width: `${Math.max(8, Math.min(100, confPct))}%` }}
                    />
                  </div>
                </div>

                {/* 1-Line Formula Trace */}
                <p className="rounded-lg border border-slate-100 bg-slate-50/70 px-2.5 py-1.5 font-mono text-[10px] leading-relaxed text-slate-600">
                  {item.score_breakdown || item.rank_explanation}
                </p>
              </div>

              {/* Actions */}
              <div className="mt-4 flex items-center gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => onToggleShortlist(item.id, !item.is_shortlisted)}
                  className={`inline-flex h-11 items-center justify-center gap-1 rounded-lg border px-3 text-xs font-semibold transition ${
                    item.is_shortlisted
                      ? 'border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100'
                      : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                  aria-label={item.is_shortlisted ? `Remove ${item.id} from shortlist` : `Shortlist ${item.id}`}
                >
                  <Star className={`h-4 w-4 ${item.is_shortlisted ? 'fill-amber-400 text-amber-500' : 'text-slate-400'}`} />
                  <span className="hidden sm:inline">{item.is_shortlisted ? 'Saved' : 'Save'}</span>
                </button>

                <button
                  type="button"
                  onClick={() => onToggleCompare(item.id)}
                  className={`inline-flex h-11 items-center justify-center gap-1 rounded-lg border px-2.5 text-xs font-medium transition ${
                    isCompared
                      ? 'border-slate-900 bg-slate-900 text-white'
                      : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                  title="Compare side by side"
                >
                  {isCompared ? <CheckSquare className="h-4 w-4" /> : <Square className="h-4 w-4 text-slate-400" />}
                </button>

                <button
                  type="button"
                  onClick={() => onInspect(item.id)}
                  className="inline-flex h-11 flex-1 items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3 text-xs font-semibold text-white transition hover:bg-slate-800"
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
