import { GitCompareArrows, Plus, ShieldCheck, SlidersHorizontal, Star } from 'lucide-react'
import type { ListingsSummary } from '../types'

interface HeaderProps {
  summary: ListingsSummary
  compareCount: number
  onOpenShortlist: () => void
  onOpenCompare: () => void
  onOpenAssumptions: () => void
  onOpenMethodology: () => void
  onOpenAdd: () => void
}

export function Header({
  summary,
  compareCount,
  onOpenShortlist,
  onOpenCompare,
  onOpenAssumptions,
  onOpenMethodology,
  onOpenAdd,
}: HeaderProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between gap-2 px-4 sm:px-6">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-xs font-bold tracking-tight text-white">
            DL
          </div>
          <div className="min-w-0">
            <h1 className="truncate text-base font-bold tracking-tight text-slate-900">
              DealLens
            </h1>
            <p className="truncate text-[11px] text-slate-500 tabular-nums">
              {summary.pass} viable of {summary.total}
            </p>
          </div>
        </div>

        <nav className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          <button
            type="button"
            onClick={onOpenShortlist}
            aria-label={`Shortlist (${summary.shortlisted} of 3)`}
            className="inline-flex h-9 shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-700 transition hover:bg-slate-50"
          >
            <Star
              className={`h-3.5 w-3.5 ${
                summary.shortlisted > 0 ? 'fill-amber-400 text-amber-500' : 'text-slate-400'
              }`}
            />
            <span className="tabular-nums">{summary.shortlisted}/3</span>
          </button>

          <button
            type="button"
            onClick={onOpenCompare}
            aria-label="Compare deals side by side"
            className="hidden h-9 shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:inline-flex"
          >
            <GitCompareArrows className="h-3.5 w-3.5 text-slate-500" />
            <span>Compare</span>
            {compareCount > 0 && (
              <span className="tabular-nums rounded-full bg-slate-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                {compareCount}
              </span>
            )}
          </button>

          <button
            type="button"
            onClick={onOpenMethodology}
            aria-label="Why trust DealLens"
            className="hidden h-9 shrink-0 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:inline-flex"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            <span>Why Trust</span>
          </button>

          <button
            type="button"
            onClick={onOpenAssumptions}
            aria-label="Assumptions and Settings"
            title="Assumptions & Settings"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center gap-1.5 rounded-lg border border-slate-200 bg-white text-xs font-medium text-slate-700 transition hover:bg-slate-50 sm:w-auto sm:px-3"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-slate-600" />
            <span className="hidden sm:inline">Assumptions</span>
          </button>

          <button
            type="button"
            onClick={onOpenAdd}
            aria-label="Add or upload listings"
            className="inline-flex h-9 shrink-0 items-center gap-1 rounded-lg bg-slate-900 px-3 text-xs font-semibold text-white transition hover:bg-slate-800"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>Add</span>
          </button>
        </nav>
      </div>
    </header>
  )
}
