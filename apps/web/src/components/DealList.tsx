import { AlertTriangle, ArrowUpDown, CheckSquare, ChevronRight, Search, Square, Star } from 'lucide-react'
import { useMemo, useState } from 'react'
import {
  bucketClasses,
  dataTrustLabel,
  dataTrustTextClass,
  firstFailedGateLabel,
  fmtMult,
  fmtPct,
  fmtUSD,
  friendlyQuarantineReason,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { BucketType, ListingsSummary, RankedListing } from '../types'

export type TabKey = BucketType | 'SHORTLIST' | 'ALL'
type SortKey = 'rank' | 'flip_profit' | 'monthly_cf' | 'lowest_price' | 'highest_trust'

interface DealListProps {
  listings: RankedListing[]
  summary: ListingsSummary
  activeTab: TabKey
  compareIds: string[]
  onTabChange: (tab: TabKey) => void
  onInspect: (id: string) => void
  onToggleShortlist: (id: string, next: boolean) => void
  onToggleCompare: (id: string) => void
}

export function DealList({
  listings,
  summary,
  activeTab,
  compareIds,
  onTabChange,
  onInspect,
  onToggleShortlist,
  onToggleCompare,
}: DealListProps) {
  const [query, setQuery] = useState('')
  const [strategyFilter, setStrategyFilter] = useState<'all' | 'flip' | 'bh' | 'brrrr'>('all')
  const [sortBy, setSortBy] = useState<SortKey>('rank')

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    const matches = listings.filter((item) => {
      if (activeTab === 'SHORTLIST' && !item.is_shortlisted) return false
      if (activeTab !== 'ALL' && activeTab !== 'SHORTLIST' && item.decision_bucket !== activeTab) return false
      if (strategyFilter !== 'all') {
        const t = (item.best_track || item.diag_track || '').toLowerCase()
        if (t !== strategyFilter) return false
      }
      if (!q) return true
      const hay = `${item.id} ${item.prop.address} ${item.prop.city} ${item.prop.state} ${item.prop.zip} ${item.prop.source}`.toLowerCase()
      return hay.includes(q)
    })

    const sorted = [...matches]
    sorted.sort((a, b) => {
      switch (sortBy) {
        case 'flip_profit':
          return (b.flip?.nfp ?? -Infinity) - (a.flip?.nfp ?? -Infinity)
        case 'monthly_cf': {
          const cfA = a.bh?.cf_mo ?? a.brrrr?.cf_mo ?? -Infinity
          const cfB = b.bh?.cf_mo ?? b.brrrr?.cf_mo ?? -Infinity
          return cfB - cfA
        }
        case 'lowest_price':
          return (a.prop.list_price ?? Infinity) - (b.prop.list_price ?? Infinity)
        case 'highest_trust':
          return b.dq.confidence_C - a.dq.confidence_C
        default:
          return a.rank_overall - b.rank_overall
      }
    })
    return sorted
  }, [listings, activeTab, query, strategyFilter, sortBy])

  const tabs: Array<{ key: TabKey; label: string; count: number; dot: string }> = [
    { key: 'PASS', label: 'Viable', count: summary.pass, dot: 'bg-emerald-500' },
    { key: 'SHORTLIST', label: 'Shortlist', count: summary.shortlisted, dot: 'bg-amber-400' },
    { key: 'WATCHLIST', label: 'Watch', count: summary.watchlist, dot: 'bg-amber-500' },
    { key: 'REJECTED', label: 'Skipped', count: summary.rejected, dot: 'bg-slate-400' },
    { key: 'QUARANTINED', label: 'Blocked', count: summary.quarantined, dot: 'bg-rose-500' },
    { key: 'ALL', label: 'All', count: summary.total, dot: 'bg-slate-900' },
  ]

  function keyMetricText(item: RankedListing): string {
    if (item.decision_bucket === 'QUARANTINED') {
      const reason = item.dq.quarantine_reasons[0]
      return reason ? friendlyQuarantineReason(reason) : 'Blocked data / off-market'
    }
    if (item.decision_bucket === 'REJECTED' || item.decision_bucket === 'WATCHLIST') {
      const failed = firstFailedGateLabel(item)
      if (failed) return failed
    }
    const t = item.best_track || item.diag_track
    if (t === 'flip' && item.flip) {
      return `Profit ${fmtUSD(item.flip.nfp, true)} · ${fmtPct(item.flip.margin_arv, 1)}`
    }
    if (t === 'brrrr' && item.brrrr) {
      return `Cash Back ${fmtPct(item.brrrr.cap_recov_pct, 0)} · ${fmtUSD(item.brrrr.cf_mo)}/mo`
    }
    if (item.bh) {
      return `${fmtUSD(item.bh.cf_mo)}/mo · DSCR ${fmtMult(item.bh.dscr_econ)}`
    }
    return '—'
  }

  return (
    <section id="deal-funnel" className="scroll-mt-20 rounded-2xl border border-slate-200/90 bg-white">
      <div className="space-y-3 border-b border-slate-100 p-4 sm:p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-base font-bold tracking-tight text-slate-900">All Listings</h2>
          <p className="text-xs text-slate-500 tabular-nums">
            {summary.total} scanned → <strong className="text-emerald-700">{summary.pass} viable</strong> ·{' '}
            {summary.quarantined} blocked
          </p>
        </div>

        <div className="flex gap-1.5 overflow-x-auto pb-0.5">
          {tabs.map((tab) => {
            const active = activeTab === tab.key
            return (
              <button
                key={tab.key}
                type="button"
                onClick={() => onTabChange(tab.key)}
                className={`inline-flex h-9 shrink-0 items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold transition ${
                  active
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                <span className={`h-1.5 w-1.5 rounded-full ${active ? 'bg-white' : tab.dot}`} />
                <span>{tab.label}</span>
                <span
                  className={`tabular-nums rounded-full px-1.5 py-0.5 text-[10px] ${
                    active ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  {tab.count}
                </span>
              </button>
            )
          })}
        </div>

        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 sm:max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search address, city, ZIP…"
              className="h-10 w-full rounded-xl border border-slate-200 bg-slate-50/70 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-400 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-2 gap-2 sm:flex sm:items-center">
            <select
              aria-label="Filter by strategy"
              value={strategyFilter}
              onChange={(e) => setStrategyFilter(e.target.value as 'all' | 'flip' | 'bh' | 'brrrr')}
              className="h-10 rounded-xl border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-700 focus:border-slate-400 focus:outline-none"
            >
              <option value="all">All Strategies</option>
              <option value="bh">Buy & Hold</option>
              <option value="flip">Flip</option>
              <option value="brrrr">BRRRR</option>
            </select>

            <label className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 text-xs text-slate-500">
              <ArrowUpDown className="h-3.5 w-3.5 shrink-0 text-slate-400" />
              <span className="sr-only">Sort by</span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as SortKey)}
                className="h-full w-full bg-transparent text-xs font-semibold text-slate-800 focus:outline-none"
              >
                <option value="rank">Best Rank</option>
                <option value="monthly_cf">Highest Cash Flow</option>
                <option value="flip_profit">Highest Flip Profit</option>
                <option value="lowest_price">Lowest Price</option>
                <option value="highest_trust">Highest Trust</option>
              </select>
            </label>
          </div>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="p-10 text-center text-sm text-slate-500">
          {activeTab === 'SHORTLIST'
            ? 'No saved picks yet. Tap the star on any deal to shortlist it.'
            : 'No listings match your filter.'}
        </div>
      ) : (
        <>
          {/* Desktop Table */}
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="w-10 px-3 py-2.5 text-center">Save</th>
                  <th className="w-10 px-2 py-2.5 text-center">Cmp</th>
                  <th className="px-3 py-2.5">Rank</th>
                  <th className="px-3 py-2.5">Property</th>
                  <th className="px-3 py-2.5">Strategy</th>
                  <th className="px-3 py-2.5 text-right">Score</th>
                  <th className="px-3 py-2.5 text-right">Trust</th>
                  <th className="px-3 py-2.5 text-right">List / Rehab</th>
                  <th className="px-3 py-2.5 text-right">ARV / Rent</th>
                  <th className="px-3 py-2.5">Key Metric</th>
                  <th className="w-8 px-3 py-2.5"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((item) => {
                  const isCompared = compareIds.includes(item.id)
                  const confPct = Math.round(item.dq.confidence_C * 100)
                  const effArv = item.verified_arv ?? item.prop.arv_estimate
                  const effRent = item.verified_rent ?? item.prop.rent_estimate_monthly
                  return (
                    <tr
                      key={item.id}
                      onClick={() => onInspect(item.id)}
                      className="cursor-pointer transition hover:bg-slate-50/80"
                    >
                      <td
                        className="px-3 py-3 text-center"
                        onClick={(e) => {
                          e.stopPropagation()
                          onToggleShortlist(item.id, !item.is_shortlisted)
                        }}
                      >
                        <button
                          type="button"
                          className="inline-flex h-8 w-8 items-center justify-center rounded-md hover:bg-slate-100"
                          aria-label={`Toggle shortlist for ${item.id}`}
                        >
                          <Star
                            className={`h-4 w-4 ${item.is_shortlisted ? 'fill-amber-400 text-amber-500' : 'text-slate-300'}`}
                          />
                        </button>
                      </td>
                      <td
                        className="px-2 py-3 text-center"
                        onClick={(e) => {
                          e.stopPropagation()
                          onToggleCompare(item.id)
                        }}
                      >
                        <button
                          type="button"
                          className="inline-flex h-8 w-8 items-center justify-center rounded-md hover:bg-slate-100"
                          aria-label={`Toggle compare for ${item.id}`}
                        >
                          {isCompared ? (
                            <CheckSquare className="h-4 w-4 text-slate-900" />
                          ) : (
                            <Square className="h-4 w-4 text-slate-300" />
                          )}
                        </button>
                      </td>
                      <td className="px-3 py-3 tabular-nums whitespace-nowrap">
                        <span className="font-semibold text-slate-900">#{item.rank_overall}</span>
                        {item.is_top_3 && (
                          <span className="ml-1.5 rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-bold text-white">
                            Top 3
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex items-center gap-1.5">
                          <span className="font-semibold text-slate-900">{item.prop.address}</span>
                          <span className="font-mono text-[10px] text-slate-400">{item.id}</span>
                        </div>
                        <p className="text-xs text-slate-500">
                          {item.prop.city}, {item.prop.state} {item.prop.zip}
                        </p>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex flex-wrap items-center gap-1">
                          <span className={`rounded border px-1.5 py-0.5 text-[11px] font-medium ${trackClasses(item.best_track || item.diag_track)}`}>
                            {item.best_track ? trackLabel(item.best_track) : trackLabel(item.diag_track)}
                          </span>
                          {item.decision_bucket !== 'PASS' && (
                            <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${bucketClasses(item.decision_bucket)}`}>
                              {item.decision_bucket === 'QUARANTINED' ? 'BLOCKED' : item.decision_bucket === 'REJECTED' ? 'SKIPPED' : 'WATCH'}
                            </span>
                          )}
                          {item.conditional_pick && (
                            <AlertTriangle className="h-3.5 w-3.5 text-amber-600" aria-label="Verify flagged input" />
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-3 text-right text-sm font-bold tabular-nums text-slate-900">
                        {item.decision_bucket === 'PASS' ? item.final_score.toFixed(1) : '—'}
                      </td>
                      <td className="px-3 py-3 text-right text-xs tabular-nums whitespace-nowrap">
                        <div className="font-semibold text-slate-900">{confPct}%</div>
                        <div className={`text-[11px] font-medium ${dataTrustTextClass(item.dq.confidence_C)}`}>
                          {dataTrustLabel(item.dq.confidence_C)}
                        </div>
                      </td>
                      <td className="px-3 py-3 text-right text-xs tabular-nums whitespace-nowrap">
                        <div className="font-semibold text-slate-900">{fmtUSD(item.prop.list_price, true)}</div>
                        <div className="text-slate-500">Rehab {fmtUSD(item.prop.repair_estimate, true)}</div>
                      </td>
                      <td className="px-3 py-3 text-right text-xs tabular-nums whitespace-nowrap">
                        <div className="font-semibold text-slate-900">{fmtUSD(effArv, true)}</div>
                        <div className="text-slate-500">{effRent ? `${fmtUSD(effRent)}/mo` : '—'}</div>
                      </td>
                      <td className="max-w-xs truncate px-3 py-3 text-xs text-slate-600">
                        {keyMetricText(item)}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <ChevronRight className="h-4 w-4 text-slate-400" />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {/* Minimal Mobile Card Stack */}
          <div className="divide-y divide-slate-100 md:hidden">
            {filtered.map((item) => {
              const confPct = Math.round(item.dq.confidence_C * 100)
              const effArv = item.verified_arv ?? item.prop.arv_estimate
              const effRent = item.verified_rent ?? item.prop.rent_estimate_monthly
              return (
                <div
                  key={item.id}
                  onClick={() => onInspect(item.id)}
                  className="flex items-start justify-between gap-3 p-4 active:bg-slate-50"
                >
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="tabular-nums text-xs font-bold text-slate-900">#{item.rank_overall}</span>
                      <span className="font-mono text-[10px] text-slate-400">{item.id}</span>
                      <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${trackClasses(item.best_track || item.diag_track)}`}>
                        {item.best_track ? trackLabel(item.best_track) : trackLabel(item.diag_track)}
                      </span>
                      {item.decision_bucket !== 'PASS' && (
                        <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${bucketClasses(item.decision_bucket)}`}>
                          {item.decision_bucket === 'QUARANTINED' ? 'BLOCKED' : item.decision_bucket === 'REJECTED' ? 'SKIPPED' : 'WATCH'}
                        </span>
                      )}
                    </div>
                    <p className="truncate text-sm font-bold text-slate-900">{item.prop.address}</p>
                    <p className="text-xs text-slate-500">
                      {item.prop.city}, {item.prop.state}
                    </p>
                    <p className="pt-0.5 text-[11px] tabular-nums text-slate-500">
                      List <strong className="text-slate-800">{fmtUSD(item.prop.list_price, true)}</strong> · ARV{' '}
                      <strong className="text-slate-800">{fmtUSD(effArv, true)}</strong>
                      {effRent ? ` · ${fmtUSD(effRent)}/mo` : ''}
                    </p>
                    <p className="text-xs font-medium text-slate-800 tabular-nums">
                      {item.decision_bucket === 'PASS' ? (
                        <>
                          <strong>Score {item.final_score.toFixed(1)}</strong> ·{' '}
                        </>
                      ) : null}
                      {keyMetricText(item)} ·{' '}
                      <span className={dataTrustTextClass(item.dq.confidence_C)}>
                        {confPct}% {dataTrustLabel(item.dq.confidence_C)}
                      </span>
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      onToggleShortlist(item.id, !item.is_shortlisted)
                    }}
                    className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition ${
                      item.is_shortlisted
                        ? 'border-amber-300 bg-amber-50'
                        : 'border-slate-200 bg-white'
                    }`}
                    aria-label={`Toggle shortlist for ${item.id}`}
                  >
                    <Star
                      className={`h-4 w-4 ${
                        item.is_shortlisted ? 'fill-amber-400 text-amber-500' : 'text-slate-400'
                      }`}
                    />
                  </button>
                </div>
              )
            })}
          </div>
        </>
      )}
    </section>
  )
}
