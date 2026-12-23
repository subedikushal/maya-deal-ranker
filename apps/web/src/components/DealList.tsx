import { AlertTriangle, CheckSquare, ChevronRight, Search, Square, Star } from 'lucide-react'
import { useMemo, useState } from 'react'
import { bucketClasses, fmtMult, fmtPct, fmtUSD, trackClasses, trackLabel } from '../lib/format'
import type { BucketType, ListingsSummary, RankedListing } from '../types'

export type TabKey = BucketType | 'SHORTLIST' | 'ALL'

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

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return listings.filter((item) => {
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
  }, [listings, activeTab, query, strategyFilter])

  const tabs: Array<{ key: TabKey; label: string; count: number; dot: string }> = [
    { key: 'PASS', label: 'Pass', count: summary.pass, dot: 'bg-emerald-500' },
    { key: 'SHORTLIST', label: 'Shortlist', count: summary.shortlisted, dot: 'bg-amber-400' },
    { key: 'WATCHLIST', label: 'Watchlist', count: summary.watchlist, dot: 'bg-amber-500' },
    { key: 'REJECTED', label: 'Rejected', count: summary.rejected, dot: 'bg-slate-400' },
    { key: 'QUARANTINED', label: 'Quarantined', count: summary.quarantined, dot: 'bg-rose-500' },
    { key: 'ALL', label: 'All', count: summary.total, dot: 'bg-slate-900' },
  ]

  function keyMetricText(item: RankedListing): string {
    if (item.decision_bucket === 'QUARANTINED') {
      return item.dq.quarantine_reasons[0] || 'Quarantined'
    }
    const t = item.best_track || item.diag_track
    if (t === 'flip' && item.flip) {
      return `NFP ${fmtUSD(item.flip.nfp, true)} · ${fmtPct(item.flip.margin_arv, 1)}`
    }
    if (t === 'brrrr' && item.brrrr) {
      return `Recov ${fmtPct(item.brrrr.cap_recov_pct, 0)} · CF ${fmtUSD(item.brrrr.cf_mo)}/mo`
    }
    if (item.bh) {
      return `CF ${fmtUSD(item.bh.cf_mo)}/mo · DSCR ${fmtMult(item.bh.dscr_econ)}`
    }
    return '—'
  }

  return (
    <section id="deal-funnel" className="rounded-2xl border border-slate-200 bg-white shadow-xs">
      {/* Funnel Tabs & Controls */}
      <div className="space-y-3 border-b border-slate-200 p-4">
        <div className="flex gap-1.5 overflow-x-auto pb-1">
          {tabs.map((tab) => {
            const active = activeTab === tab.key
            return (
              <button
                key={tab.key}
                type="button"
                onClick={() => onTabChange(tab.key)}
                className={`inline-flex h-10 shrink-0 items-center gap-1.5 rounded-lg border px-3 text-xs font-semibold transition ${
                  active
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${active ? 'bg-white' : tab.dot}`} />
                <span>{tab.label}</span>
                <span
                  className={`tabular-nums rounded-full px-1.5 py-0.5 text-[11px] ${
                    active ? 'bg-white/20 text-white' : 'bg-slate-100 text-slate-700'
                  }`}
                >
                  {tab.count}
                </span>
              </button>
            )
          })}
        </div>

        <div className="flex flex-col gap-2.5 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-md">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search address, city, ZIP, ID, source…"
              className="h-10 w-full rounded-lg border border-slate-200 bg-slate-50/70 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-400 focus:bg-white focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-1.5 overflow-x-auto">
            {(['all', 'bh', 'flip', 'brrrr'] as const).map((s) => (
              <button
                key={s}
                type="button"
                onClick={() => setStrategyFilter(s)}
                className={`h-9 shrink-0 rounded-md border px-2.5 text-xs font-medium transition ${
                  strategyFilter === s
                    ? 'border-slate-800 bg-slate-800 text-white'
                    : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                }`}
              >
                {s === 'all' ? 'All Tracks' : trackLabel(s)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="p-10 text-center text-sm text-slate-500">
          {activeTab === 'SHORTLIST'
            ? 'No shortlisted properties yet. Tap the star on any deal to save it here (persists in Postgres).'
            : 'No listings match the current filter.'}
        </div>
      ) : (
        <>
          {/* Desktop Table */}
          <div className="hidden overflow-x-auto md:block">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="w-10 px-3 py-2.5 text-center">Save</th>
                  <th className="w-10 px-2 py-2.5 text-center">Cmp</th>
                  <th className="px-3 py-2.5">Rank</th>
                  <th className="px-3 py-2.5">Property</th>
                  <th className="px-3 py-2.5">Status / Track</th>
                  <th className="px-3 py-2.5 text-right">Score</th>
                  <th className="px-3 py-2.5 text-right">Conf. C</th>
                  <th className="px-3 py-2.5 text-right">List / ARV</th>
                  <th className="px-3 py-2.5">Headline Metric / Reason</th>
                  <th className="w-10 px-3 py-2.5"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filtered.map((item) => {
                  const isCompared = compareIds.includes(item.id)
                  return (
                    <tr
                      key={item.id}
                      onClick={() => onInspect(item.id)}
                      className="cursor-pointer transition hover:bg-slate-50/90"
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
                      <td className="px-3 py-3 tabular-nums">
                        <span className="font-semibold text-slate-900">#{item.rank_overall}</span>
                        {item.is_top_3 && (
                          <span className="ml-1.5 rounded bg-slate-900 px-1 py-0.5 text-[10px] font-bold text-white">
                            T3
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex items-center gap-1.5">
                          <span className="font-mono text-[11px] font-medium text-slate-500">{item.id}</span>
                          <span className="font-semibold text-slate-900">{item.prop.address}</span>
                        </div>
                        <p className="text-xs text-slate-500">
                          {item.prop.city}, {item.prop.state} {item.prop.zip} · {item.prop.property_type} · {item.prop.source}
                        </p>
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex flex-wrap items-center gap-1">
                          <span className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${bucketClasses(item.decision_bucket)}`}>
                            {item.decision_bucket}
                          </span>
                          <span className={`rounded border px-1.5 py-0.5 text-[11px] font-medium ${trackClasses(item.best_track || item.diag_track)}`}>
                            {item.best_track ? trackLabel(item.best_track) : `diag:${trackLabel(item.diag_track)}`}
                          </span>
                          {item.conditional_pick && (
                            <AlertTriangle className="h-3.5 w-3.5 text-amber-600" aria-label="Conditional pick" />
                          )}
                        </div>
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-sm font-semibold tabular-nums text-slate-900">
                        {item.decision_bucket === 'PASS' ? item.final_score.toFixed(1) : '—'}
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-xs tabular-nums text-slate-600">
                        {item.dq.confidence_C.toFixed(2)}
                      </td>
                      <td className="px-3 py-3 text-right text-xs tabular-nums">
                        <div className="font-semibold text-slate-900">{fmtUSD(item.prop.list_price, true)}</div>
                        <div className="text-slate-500">{fmtUSD(item.verified_arv ?? item.prop.arv_estimate, true)}</div>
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

          {/* Mobile Card Stack */}
          <div className="divide-y divide-slate-100 md:hidden">
            {filtered.map((item) => {
              const isCompared = compareIds.includes(item.id)
              return (
                <div
                  key={item.id}
                  onClick={() => onInspect(item.id)}
                  className="flex items-start justify-between gap-3 p-4 active:bg-slate-50"
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="tabular-nums text-xs font-bold text-slate-900">#{item.rank_overall}</span>
                      <span className="font-mono text-[11px] text-slate-500">{item.id}</span>
                      <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${bucketClasses(item.decision_bucket)}`}>
                        {item.decision_bucket}
                      </span>
                      <span className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${trackClasses(item.best_track || item.diag_track)}`}>
                        {item.best_track ? trackLabel(item.best_track) : trackLabel(item.diag_track)}
                      </span>
                    </div>
                    <p className="truncate text-sm font-bold text-slate-900">{item.prop.address}</p>
                    <p className="text-xs text-slate-500">
                      {item.prop.city}, {item.prop.state} {item.prop.zip} · {fmtUSD(item.prop.list_price, true)} / ARV{' '}
                      {fmtUSD(item.verified_arv ?? item.prop.arv_estimate, true)}
                    </p>
                    <p className="truncate text-xs font-medium text-slate-700">
                      {item.decision_bucket === 'PASS' ? `Score ${item.final_score.toFixed(1)} · ` : ''}
                      C={item.dq.confidence_C.toFixed(2)} · {keyMetricText(item)}
                    </p>
                  </div>

                  <div className="flex shrink-0 flex-col items-end gap-2">
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation()
                        onToggleShortlist(item.id, !item.is_shortlisted)
                      }}
                      className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white"
                      aria-label={`Toggle shortlist for ${item.id}`}
                    >
                      <Star className={`h-4 w-4 ${item.is_shortlisted ? 'fill-amber-400 text-amber-500' : 'text-slate-400'}`} />
                    </button>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation()
                        onToggleCompare(item.id)
                      }}
                      className={`flex h-9 w-10 items-center justify-center rounded-lg border ${
                        isCompared ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-200 bg-white text-slate-400'
                      }`}
                      aria-label={`Toggle compare for ${item.id}`}
                    >
                      {isCompared ? <CheckSquare className="h-4 w-4" /> : <Square className="h-4 w-4" />}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        </>
      )}
    </section>
  )
}
