import { Calculator, GitCompareArrows, Plus, ShieldCheck, Star } from 'lucide-react'
import type { AppSettings, ListingsSummary } from '../types'

interface HeaderProps {
  summary: ListingsSummary
  settings: AppSettings
  compareCount: number
  onOpenShortlist: () => void
  onOpenCompare: () => void
  onOpenAssumptions: () => void
  onOpenMethodology: () => void
  onOpenAdd: () => void
}

export function Header({
  summary,
  settings,
  compareCount,
  onOpenShortlist,
  onOpenCompare,
  onOpenAssumptions,
  onOpenMethodology,
  onOpenAdd,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/95 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-sm font-bold text-white shadow-xs">
            DL
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="truncate text-base font-bold tracking-tight text-slate-900 sm:text-lg">
                DealLens
              </h1>
              <span
                className="hidden rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-800 sm:inline-flex"
                title="BayesGate v2 — Bayesian Gated Multi-Track Underwriting Engine"
              >
                BayesGate v2 · {settings.levered ? 'Levered' : 'All-Cash'}
              </span>
            </div>
            <p className="truncate text-xs text-slate-500">
              {summary.total} listings → <strong className="text-slate-800">{summary.pass} Pass</strong>
              {summary.watchlist > 0 ? ` · ${summary.watchlist} Watch` : ''} ·{' '}
              <span className="text-rose-700">{summary.quarantined} Blocked</span>
            </p>
          </div>
        </div>

        <nav className="flex w-full items-center gap-1.5 overflow-x-auto pb-0.5 sm:w-auto sm:gap-2 sm:pb-0">
          <button
            type="button"
            onClick={onOpenShortlist}
            aria-label={`Shortlist (${summary.shortlisted} of 3)`}
            className="inline-flex h-10 min-w-[44px] shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:px-3"
          >
            <Star className={`h-3.5 w-3.5 ${summary.shortlisted > 0 ? 'fill-amber-400 text-amber-500' : 'text-slate-400'}`} />
            <span className="hidden sm:inline">Shortlist</span>
            <span
              className={`tabular-nums rounded-full px-1.5 py-0.5 text-[11px] font-semibold ${
                summary.shortlisted >= 3
                  ? 'bg-emerald-100 text-emerald-800'
                  : 'bg-slate-100 text-slate-800'
              }`}
            >
              {summary.shortlisted}/3
            </span>
          </button>

          <button
            type="button"
            onClick={onOpenCompare}
            aria-label="Compare deals side by side"
            title="Compare deals side by side"
            className="inline-flex h-10 min-w-[44px] shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:px-3"
          >
            <GitCompareArrows className="h-3.5 w-3.5 text-slate-500" />
            <span>Compare</span>
            {compareCount > 0 && (
              <span className="tabular-nums rounded-full bg-slate-900 px-1.5 py-0.5 text-[11px] font-semibold text-white">
                {compareCount}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={onOpenAssumptions}
            aria-label="Assumptions and Settings"
            title="Assumptions & Settings"
            className="inline-flex h-10 min-w-[44px] shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:px-3"
          >
            <Calculator className="h-3.5 w-3.5 text-slate-500" />
            <span className="md:hidden">Rules</span>
            <span className="hidden md:inline">Assumptions</span>
          </button>

          <button
            type="button"
            onClick={onOpenMethodology}
            aria-label="Math, Proofs, and 52-Week Benchmark"
            title="Math, Proofs & 52-Week Simulation"
            className="inline-flex h-10 min-w-[44px] shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:px-3"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            <span>Proofs</span>
          </button>

          <button
            type="button"
            onClick={onOpenAdd}
            aria-label="Add or upload listings"
            className="inline-flex h-10 min-w-[44px] shrink-0 items-center gap-1.5 rounded-lg bg-slate-900 px-3 text-xs font-semibold text-white shadow-xs transition hover:bg-slate-800"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Add</span>
          </button>
        </nav>
      </div>
    </header>
  )
}
