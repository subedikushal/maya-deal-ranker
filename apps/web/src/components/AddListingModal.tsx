import { Loader2, Plus, Upload, X } from 'lucide-react'
import { useState } from 'react'
import { api } from '../lib/api'

interface AddListingModalProps {
  open: boolean
  onClose: () => void
  onAdded: () => Promise<void>
}

export function AddListingModal({ open, onClose, onAdded }: AddListingModalProps) {
  const [tab, setTab] = useState<'single' | 'csv'>('single')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [csvText, setCsvText] = useState('')
  const [csvMode, setCsvMode] = useState<'append' | 'replace'>('append')

  const [form, setForm] = useState({
    id: `M${Math.floor(100 + Math.random() * 899)}`,
    address: '',
    city: 'Fort Worth',
    state: 'TX',
    zip: '76114',
    property_type: 'Single Family',
    beds: '3',
    baths: '2',
    sqft: '1800',
    year_built: '1992',
    list_price: '175000',
    arv_estimate: '285000',
    repair_estimate: '30000',
    rent_estimate_monthly: '2400',
    days_listed: '10',
    status: 'Active',
    source: 'MLS Direct',
  })

  if (!open) return null

  async function submitSingle(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.createListing({
        ...form,
        beds: Number(form.beds) || 0,
        baths: Number(form.baths) || 0,
        sqft: Number(form.sqft),
        year_built: Number(form.year_built) || 1995,
        list_price: Number(form.list_price),
        arv_estimate: form.arv_estimate ? Number(form.arv_estimate) : null,
        repair_estimate: Number(form.repair_estimate) || 0,
        rent_estimate_monthly: form.rent_estimate_monthly ? Number(form.rent_estimate_monthly) : null,
        days_listed: Number(form.days_listed) || 0,
      })
      await onAdded()
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add listing')
    } finally {
      setBusy(false)
    }
  }

  async function submitCsv(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await api.uploadCsv(csvText, csvMode)
      await onAdded()
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to import CSV')
    } finally {
      setBusy(false)
    }
  }

  function handleFile(file: File | undefined) {
    if (!file) return
    const reader = new FileReader()
    reader.onload = () => setCsvText(String(reader.result || ''))
    reader.readAsText(file)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/45 sm:items-center sm:p-4" onClick={onClose}>
      <div
        className="flex max-h-[92vh] w-full max-w-xl flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-5 py-3.5">
          <h2 className="text-base font-bold text-slate-900">Add Listings</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close add listings modal"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex gap-1 border-b border-slate-200 bg-slate-50 px-5 py-2">
          <button
            type="button"
            onClick={() => setTab('single')}
            className={`inline-flex h-10 items-center gap-1.5 rounded-md px-3 text-xs font-semibold ${
              tab === 'single' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
            }`}
          >
            <Plus className="h-3.5 w-3.5" /> Single Property
          </button>
          <button
            type="button"
            onClick={() => setTab('csv')}
            className={`inline-flex h-10 items-center gap-1.5 rounded-md px-3 text-xs font-semibold ${
              tab === 'csv' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
            }`}
          >
            <Upload className="h-3.5 w-3.5" /> Upload / Paste CSV
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-5">
          {error && (
            <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
              {error}
            </div>
          )}

          {tab === 'single' ? (
            <form onSubmit={(e) => void submitSingle(e)} className="grid grid-cols-2 gap-3 text-xs">
              <label className="col-span-1">
                <span className="font-medium text-slate-700">ID</span>
                <input required value={form.id} onChange={(e) => setForm({ ...form, id: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label className="col-span-1">
                <span className="font-medium text-slate-700">Source</span>
                <select value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2">
                  <option>MLS Direct</option>
                  <option>Agent Listing</option>
                  <option>Partner Feed</option>
                  <option>Wholesaler Email</option>
                  <option>Legacy System</option>
                </select>
              </label>
              <label className="col-span-2">
                <span className="font-medium text-slate-700">Street Address</span>
                <input required placeholder="123 Oak Ave" value={form.address} onChange={(e) => setForm({ ...form, address: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5" />
              </label>
              <label>
                <span className="font-medium text-slate-700">City</span>
                <input required value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5" />
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label>
                  <span className="font-medium text-slate-700">State</span>
                  <input required maxLength={2} value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value.toUpperCase() })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2 font-mono" />
                </label>
                <label>
                  <span className="font-medium text-slate-700">ZIP</span>
                  <input required value={form.zip} onChange={(e) => setForm({ ...form, zip: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2 font-mono" />
                </label>
              </div>
              <label>
                <span className="font-medium text-slate-700">List Price ($)</span>
                <input required type="number" value={form.list_price} onChange={(e) => setForm({ ...form, list_price: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label>
                <span className="font-medium text-slate-700">ARV Estimate ($)</span>
                <input type="number" value={form.arv_estimate} onChange={(e) => setForm({ ...form, arv_estimate: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label>
                <span className="font-medium text-slate-700">Repair Est. ($)</span>
                <input type="number" value={form.repair_estimate} onChange={(e) => setForm({ ...form, repair_estimate: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label>
                <span className="font-medium text-slate-700">Rent Est. ($/mo)</span>
                <input type="number" value={form.rent_estimate_monthly} onChange={(e) => setForm({ ...form, rent_estimate_monthly: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label>
                <span className="font-medium text-slate-700">Sqft</span>
                <input required type="number" value={form.sqft} onChange={(e) => setForm({ ...form, sqft: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-2.5 font-mono" />
              </label>
              <label>
                <span className="font-medium text-slate-700">Type</span>
                <select value={form.property_type} onChange={(e) => setForm({ ...form, property_type: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2">
                  <option>Single Family</option>
                  <option>Townhouse</option>
                  <option>Duplex</option>
                  <option>Condo</option>
                </select>
              </label>
              <button
                type="submit"
                disabled={busy}
                className="col-span-2 mt-2 inline-flex h-11 items-center justify-center gap-2 rounded-lg bg-slate-900 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                Save & Re-Rank Deals
              </button>
            </form>
          ) : (
            <form onSubmit={(e) => void submitCsv(e)} className="space-y-3 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <input
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(e) => handleFile(e.target.files?.[0])}
                  className="text-xs text-slate-600 file:mr-2 file:rounded-md file:border file:border-slate-200 file:bg-slate-50 file:px-2.5 file:py-1.5 file:text-xs file:font-semibold"
                />
                <div className="flex gap-2">
                  <label className="inline-flex items-center gap-1">
                    <input type="radio" checked={csvMode === 'append'} onChange={() => setCsvMode('append')} /> Append
                  </label>
                  <label className="inline-flex items-center gap-1">
                    <input type="radio" checked={csvMode === 'replace'} onChange={() => setCsvMode('replace')} /> Replace all
                  </label>
                </div>
              </div>
              <textarea
                rows={8}
                required
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                placeholder="id,address,city,state,zip,property_type,beds,baths,sqft,year_built,lot_sqft,list_price,arv_estimate,repair_estimate,rent_estimate_monthly,days_listed,status,source"
                className="w-full rounded-lg border border-slate-300 p-2.5 font-mono text-[11px]"
              />
              <button
                type="submit"
                disabled={busy || !csvText.trim()}
                className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-slate-900 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
              >
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                Import CSV & Re-Rank
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}
