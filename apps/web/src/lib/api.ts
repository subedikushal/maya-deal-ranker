import type {
  AssumptionsResponse,
  ListingsResponse,
  RankedListing,
  SimulateResponse,
} from '../types'

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(init?.headers || {}),
    },
  })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const err = await res.json()
      msg = err.detail || err.message || msg
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(msg)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => req<{ status: string; db: string; listing_count: number; engine_version: string }>('/api/health'),
  getListings: () => req<ListingsResponse>('/api/listings'),
  getListing: (id: string) => req<{ listing: RankedListing }>(`/api/listings/${encodeURIComponent(id)}`),
  setShortlist: (id: string, is_shortlisted: boolean) =>
    req<{ id: string; is_shortlisted: boolean; shortlisted_count: number }>(
      `/api/listings/${encodeURIComponent(id)}/shortlist`,
      { method: 'PATCH', body: JSON.stringify({ is_shortlisted }) },
    ),
  saveNotes: (id: string, notes: string) =>
    req<{ id: string; notes: string; updated_at: string | null }>(
      `/api/listings/${encodeURIComponent(id)}/notes`,
      { method: 'PATCH', body: JSON.stringify({ notes }) },
    ),
  saveOverrides: (
    id: string,
    payload: { verified_arv?: number | null; verified_rent?: number | null; hoa_monthly?: number | null },
  ) =>
    req<{ listing: RankedListing; summary: ListingsResponse['summary']; top_3: RankedListing[] }>(
      `/api/listings/${encodeURIComponent(id)}/overrides`,
      { method: 'PATCH', body: JSON.stringify(payload) },
    ),
  simulate: (
    id: string,
    payload: {
      repair_shock_pct?: number
      arv_shock_pct?: number
      rent_shock_pct?: number
      rate_shock_bps?: number
      hold_delay_days?: number
      hoa_override?: number | null
      verified_arv?: number | null
      verified_rent?: number | null
      levered?: boolean | null
      enforce_zcta?: boolean | null
      n_mc?: number
    },
  ) =>
    req<SimulateResponse>(`/api/listings/${encodeURIComponent(id)}/simulate`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  createListing: (payload: Record<string, unknown>) =>
    req<{ listing: RankedListing }>('/api/listings', { method: 'POST', body: JSON.stringify(payload) }),
  uploadCsv: (csv_text: string, mode: 'append' | 'replace') =>
    req<{ imported: number; total: number }>('/api/listings/upload-csv', {
      method: 'POST',
      body: JSON.stringify({ csv_text, mode }),
    }),
  deleteListing: (id: string) =>
    req<{ deleted: string }>(`/api/listings/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  getAssumptions: () => req<AssumptionsResponse>('/api/assumptions'),
  updateAssumptions: (patch: { levered?: boolean; enforce_zcta?: boolean; n_mc?: number }) =>
    req<ListingsResponse>('/api/assumptions', { method: 'PATCH', body: JSON.stringify(patch) }),
  resetDemo: () => req<ListingsResponse>('/api/reset-demo', { method: 'POST' }),
}
