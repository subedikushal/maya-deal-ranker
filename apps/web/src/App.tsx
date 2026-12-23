import { AlertCircle, Database, Loader2, ShieldAlert } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { AddListingModal } from './components/AddListingModal'
import { AssumptionsDrawer } from './components/AssumptionsDrawer'
import { CompareDrawer } from './components/CompareDrawer'
import { DealDetailSheet } from './components/DealDetailSheet'
import { DealList, type TabKey } from './components/DealList'
import { Header } from './components/Header'
import { MethodologyModal } from './components/MethodologyModal'
import { TopThreeGrid } from './components/TopThreeGrid'
import { api } from './lib/api'
import type { ListingsResponse } from './types'

export default function App() {
  const [data, setData] = useState<ListingsResponse | null>(null)
  const [dbMode, setDbMode] = useState<string>('postgres')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [busyBanner, setBusyBanner] = useState(false)

  const [activeTab, setActiveTab] = useState<TabKey>('PASS')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [compareIds, setCompareIds] = useState<string[]>([])
  const [compareOpen, setCompareOpen] = useState(false)
  const [assumptionsOpen, setAssumptionsOpen] = useState(false)
  const [methodologyOpen, setMethodologyOpen] = useState(false)
  const [addOpen, setAddOpen] = useState(false)

  const loadAll = useCallback(async () => {
    setError(null)
    try {
      const [h, l] = await Promise.all([api.health().catch(() => null), api.getListings()])
      if (h) setDbMode(h.db)
      setData(l)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load listings')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadAll()
  }, [loadAll])

  const selectedListing = useMemo(
    () => data?.listings.find((x) => x.id === selectedId) ?? null,
    [data, selectedId],
  )

  const compareItems = useMemo(() => {
    if (!data) return []
    if (compareIds.length > 0) {
      return data.listings.filter((x) => compareIds.includes(x.id))
    }
    const shortlisted = data.listings.filter((x) => x.is_shortlisted)
    if (shortlisted.length >= 2) return shortlisted.slice(0, 4)
    return data.top_3
  }, [data, compareIds])

  async function handleToggleShortlist(id: string, next: boolean) {
    if (!data) return
    // Optimistic update
    setData((prev) => {
      if (!prev) return prev
      const listings = prev.listings.map((x) => (x.id === id ? { ...x, is_shortlisted: next } : x))
      const top_3 = prev.top_3.map((x) => (x.id === id ? { ...x, is_shortlisted: next } : x))
      return {
        ...prev,
        listings,
        top_3,
        summary: {
          ...prev.summary,
          shortlisted: listings.filter((x) => x.is_shortlisted).length,
        },
      }
    })
    try {
      await api.setShortlist(id, next)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update shortlist')
      void loadAll()
    }
  }

  function handleSavedNotes(id: string, notes: string) {
    setData((prev) => {
      if (!prev) return prev
      return {
        ...prev,
        listings: prev.listings.map((x) => (x.id === id ? { ...x, notes } : x)),
        top_3: prev.top_3.map((x) => (x.id === id ? { ...x, notes } : x)),
      }
    })
  }

  async function handleSavedOverrides(
    id: string,
    payload: { verified_arv?: number | null; verified_rent?: number | null; hoa_monthly?: number | null },
  ) {
    await api.saveOverrides(id, payload)
    await loadAll()
  }

  async function handleDelete(id: string) {
    await api.deleteListing(id)
    setCompareIds((prev) => prev.filter((x) => x !== id))
    await loadAll()
  }

  async function handleUpdateSettings(patch: { levered?: boolean; enforce_zcta?: boolean; n_mc?: number }) {
    setBusyBanner(true)
    try {
      const updated = await api.updateAssumptions(patch)
      setData(updated)
    } finally {
      setBusyBanner(false)
    }
  }

  async function handleResetDemo() {
    const updated = await api.resetDemo()
    setCompareIds([])
    setActiveTab('PASS')
    setData(updated)
  }

  function handleToggleCompare(id: string) {
    setCompareIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id)
      if (prev.length >= 4) return [...prev.slice(1), id]
      return [...prev, id]
    })
  }

  function handleOpenShortlist() {
    setActiveTab('SHORTLIST')
    document.getElementById('deal-funnel')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#F6F7F9] px-4">
        <Loader2 className="h-7 w-7 animate-spin text-slate-800" />
        <p className="text-sm font-medium text-slate-600">
          Running Gemini v2 underwriting & Monte Carlo simulations…
        </p>
      </div>
    )
  }

  if (error && !data) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-[#F6F7F9] px-4 text-center">
        <AlertCircle className="h-8 w-8 text-rose-600" />
        <h1 className="text-base font-bold text-slate-900">Could not load deals</h1>
        <p className="max-w-md text-sm text-slate-600">{error}</p>
        <button
          type="button"
          onClick={() => {
            setLoading(true)
            void loadAll()
          }}
          className="h-10 rounded-lg bg-slate-900 px-4 text-xs font-semibold text-white hover:bg-slate-800"
        >
          Retry
        </button>
      </div>
    )
  }

  if (!data) return null

  return (
    <div className="min-h-screen bg-[#F6F7F9]">
      <Header
        summary={data.summary}
        settings={data.settings}
        compareCount={compareIds.length}
        onOpenShortlist={handleOpenShortlist}
        onOpenCompare={() => setCompareOpen(true)}
        onOpenAssumptions={() => setAssumptionsOpen(true)}
        onOpenMethodology={() => setMethodologyOpen(true)}
        onOpenAdd={() => setAddOpen(true)}
      />

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-5 sm:px-6 sm:py-6">
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-800">
            {error}
          </div>
        )}

        {/* Actionable Data Integrity Banner for Synthetic PO-Box ZIPs */}
        {data.settings.enforce_zcta && data.summary.non_zcta_quarantined > 0 && (
          <div className="flex flex-col justify-between gap-2.5 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-xs text-amber-950 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5 sm:items-center">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-700 sm:mt-0" />
              <p>
                <strong>{data.summary.non_zcta_quarantined} listings</strong> carry non-residential USPS PO-Box ZIPs (caught via the 2026 U.S. Census ZCTA master).
                Some synthetic challenge listings invent PO-Box ZIPs.
              </p>
            </div>
            <button
              type="button"
              disabled={busyBanner}
              onClick={() => void handleUpdateSettings({ enforce_zcta: false })}
              className="h-9 shrink-0 rounded-lg border border-amber-300 bg-white px-3 text-xs font-semibold text-amber-950 transition hover:bg-amber-100 disabled:opacity-60"
            >
              {busyBanner ? 'Updating…' : 'Switch to Soft ZIP Warning'}
            </button>
          </div>
        )}

        {!data.settings.enforce_zcta && (
          <div className="flex flex-col justify-between gap-2.5 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs text-slate-700 sm:flex-row sm:items-center">
            <p>
              <strong>Soft ZIP Warning mode active:</strong> PO-Box ZIPs are scored with a confidence penalty instead of quarantined.
            </p>
            <button
              type="button"
              disabled={busyBanner}
              onClick={() => void handleUpdateSettings({ enforce_zcta: true })}
              className="h-8 shrink-0 rounded-lg border border-slate-300 bg-slate-50 px-3 text-xs font-semibold text-slate-800 hover:bg-slate-100 disabled:opacity-60"
            >
              Restore Strict 2026 ZCTA Gate
            </button>
          </div>
        )}

        <TopThreeGrid
          top3={data.top_3}
          compareIds={compareIds}
          onInspect={setSelectedId}
          onToggleShortlist={(id, next) => void handleToggleShortlist(id, next)}
          onToggleCompare={handleToggleCompare}
        />

        <DealList
          listings={data.listings}
          summary={data.summary}
          activeTab={activeTab}
          compareIds={compareIds}
          onTabChange={setActiveTab}
          onInspect={setSelectedId}
          onToggleShortlist={(id, next) => void handleToggleShortlist(id, next)}
          onToggleCompare={handleToggleCompare}
        />

        <footer className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pb-6 pt-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <Database className="h-3.5 w-3.5 text-emerald-600" />
            <span>
              Persisted in <strong>{dbMode === 'postgres' ? 'Neon Postgres' : 'SQLite (test)'}</strong> · Computed in{' '}
              <span className="font-mono">{data.compute_ms} ms</span> · MC n={data.settings.n_mc.toLocaleString()}
            </span>
          </div>
          <div className="flex items-center gap-3">
            <button type="button" onClick={() => setAssumptionsOpen(true)} className="hover:text-slate-900 hover:underline">
              Assumptions
            </button>
            <button type="button" onClick={() => setMethodologyOpen(true)} className="hover:text-slate-900 hover:underline">
              23/23 Proofs & Sim
            </button>
            <a href="/api/export.csv" className="hover:text-slate-900 hover:underline">
              Export CSV
            </a>
          </div>
        </footer>
      </main>

      <DealDetailSheet
        listing={selectedListing}
        globalLevered={data.settings.levered}
        onClose={() => setSelectedId(null)}
        onToggleShortlist={(id, next) => void handleToggleShortlist(id, next)}
        onSavedNotes={handleSavedNotes}
        onSavedOverrides={handleSavedOverrides}
        onDelete={handleDelete}
      />

      <CompareDrawer
        open={compareOpen}
        items={compareItems}
        onClose={() => setCompareOpen(false)}
        onInspect={setSelectedId}
        onRemove={(id) => setCompareIds((prev) => prev.filter((x) => x !== id))}
      />

      <AssumptionsDrawer
        open={assumptionsOpen}
        settings={data.settings}
        onClose={() => setAssumptionsOpen(false)}
        onUpdateSettings={handleUpdateSettings}
        onResetDemo={handleResetDemo}
      />

      <AddListingModal
        open={addOpen}
        onClose={() => setAddOpen(false)}
        onAdded={loadAll}
      />

      <MethodologyModal
        open={methodologyOpen}
        onClose={() => setMethodologyOpen(false)}
      />
    </div>
  )
}
