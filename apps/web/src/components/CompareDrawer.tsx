import { X } from 'lucide-react'
import { bucketClasses, fmtMult, fmtPct, fmtUSD, trackClasses, trackLabel } from '../lib/format'
import type { RankedListing } from '../types'

interface CompareDrawerProps {
  open: boolean
  items: RankedListing[]
  onClose: () => void
  onInspect: (id: string) => void
  onRemove: (id: string) => void
}

interface CompareRow {
  label: string
  values: Array<string>
  raws?: Array<number | null>
  better?: 'high' | 'low'
}

export function CompareDrawer({ open, items, onClose, onInspect, onRemove }: CompareDrawerProps) {
  if (!open) return null

  const rows: CompareRow[] = [
    {
      label: 'Bucket / Track',
      values: items.map((d) => `${d.decision_bucket} · ${d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track)}`),
    },
    {
      label: 'Final Score (0–100)',
      values: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score.toFixed(1) : '—')),
      raws: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score : null)),
      better: 'high',
    },
    {
      label: 'Confidence C',
      values: items.map((d) => d.dq.confidence_C.toFixed(2)),
      raws: items.map((d) => d.dq.confidence_C),
      better: 'high',
    },
    {
      label: 'List Price',
      values: items.map((d) => fmtUSD(d.prop.list_price)),
      raws: items.map((d) => d.prop.list_price),
      better: 'low',
    },
    {
      label: 'Repair Est. (R0)',
      values: items.map((d) => fmtUSD(d.prop.repair_estimate)),
      raws: items.map((d) => d.prop.repair_estimate),
      better: 'low',
    },
    {
      label: 'Raw ARV',
      values: items.map((d) => fmtUSD(d.prop.arv_estimate)),
    },
    {
      label: 'Bayesian Shrunk ARV',
      values: items.map((d) => fmtUSD(d.mc.flip?.arv_post_shrinkage)),
    },
    {
      label: 'Flip Net Profit',
      values: items.map((d) => fmtUSD(d.flip?.nfp)),
      raws: items.map((d) => d.flip?.nfp ?? null),
      better: 'high',
    },
    {
      label: 'Flip Margin / ARV',
      values: items.map((d) => fmtPct(d.flip?.margin_arv, 1)),
      raws: items.map((d) => d.flip?.margin_arv ?? null),
      better: 'high',
    },
    {
      label: 'Flip P(Clear Hurdle)',
      values: items.map((d) => fmtPct(d.mc.flip?.p_clear_hurdle, 1)),
      raws: items.map((d) => d.mc.flip?.p_clear_hurdle ?? null),
      better: 'high',
    },
    {
      label: 'Flip P10 Downside',
      values: items.map((d) => fmtUSD(d.mc.flip?.nfp_p10)),
      raws: items.map((d) => d.mc.flip?.nfp_p10 ?? null),
      better: 'high',
    },
    {
      label: 'Flip MAO',
      values: items.map((d) => fmtUSD(d.flip?.mao)),
    },
    {
      label: 'BH Monthly Cash Flow',
      values: items.map((d) => fmtUSD(d.bh?.cf_mo)),
      raws: items.map((d) => d.bh?.cf_mo ?? null),
      better: 'high',
    },
    {
      label: 'BH Cash-on-Cash',
      values: items.map((d) => fmtPct(d.bh?.coc, 1)),
      raws: items.map((d) => d.bh?.coc ?? null),
      better: 'high',
    },
    {
      label: 'BH Cap Rate (All-In)',
      values: items.map((d) => fmtPct(d.bh?.cap_all_in, 1)),
      raws: items.map((d) => d.bh?.cap_all_in ?? null),
      better: 'high',
    },
    {
      label: 'BH Econ DSCR',
      values: items.map((d) => fmtMult(d.bh?.dscr_econ)),
      raws: items.map((d) => d.bh?.dscr_econ ?? null),
      better: 'high',
    },
    {
      label: 'BRRRR Cash Left In',
      values: items.map((d) => fmtUSD(d.brrrr?.clid)),
      raws: items.map((d) => d.brrrr?.clid ?? null),
      better: 'low',
    },
    {
      label: 'BRRRR Cap Recovery',
      values: items.map((d) => fmtPct(d.brrrr?.cap_recov_pct, 1)),
      raws: items.map((d) => d.brrrr?.cap_recov_pct ?? null),
      better: 'high',
    },
    {
      label: 'BE ARV Cushion',
      values: items.map((d) => fmtPct(d.breakevens?.flip_be_arv_cushion_pct, 1)),
      raws: items.map((d) => d.breakevens?.flip_be_arv_cushion_pct ?? null),
      better: 'high',
    },
    {
      label: 'BE Rent Cushion',
      values: items.map((d) => fmtPct(d.breakevens?.bh_be_rent_cushion_pct, 1)),
      raws: items.map((d) => d.breakevens?.bh_be_rent_cushion_pct ?? null),
      better: 'high',
    },
    {
      label: 'HOA Used (mo)',
      values: items.map((d) => `${fmtUSD(d.hoa_used)}${d.hoa_imputed ? ' (est.)' : ''}`),
    },
    {
      label: 'Data Flags',
      values: items.map((d) => (d.dq.flag_codes.length > 0 ? d.dq.flag_codes.join(', ') : 'Clean')),
    },
  ]

  function bestIdx(row: CompareRow): number | null {
    if (!row.raws || !row.better) return null
    const valid = row.raws.map((v, i) => ({ v, i })).filter((x): x is { v: number; i: number } => x.v !== null && !Number.isNaN(x.v))
    if (valid.length < 2) return null
    const target = row.better === 'high' ? Math.max(...valid.map((x) => x.v)) : Math.min(...valid.map((x) => x.v))
    const winners = valid.filter((x) => x.v === target)
    return winners.length === 1 ? winners[0].i : null
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 sm:items-center sm:p-4" onClick={onClose}>
      <div
        className="flex max-h-[92vh] w-full max-w-6xl flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Side-by-Side Comparison</h2>
            <p className="text-xs text-slate-500">
              Comparing {items.length} deals. Best numerical value per row is highlighted in emerald.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="overflow-auto">
          <table className="w-full min-w-[640px] border-collapse text-left text-xs sm:text-sm">
            <thead className="sticky top-0 z-10 bg-slate-50">
              <tr className="border-b border-slate-200">
                <th className="sticky left-0 z-20 w-44 bg-slate-50 px-4 py-3 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Metric
                </th>
                {items.map((d) => (
                  <th key={d.id} className="min-w-[170px] border-l border-slate-200 px-4 py-3 align-top">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="font-mono text-[11px] text-slate-500">#{d.rank_overall} · {d.id}</span>
                        <button
                          type="button"
                          onClick={() => {
                            onClose()
                            onInspect(d.id)
                          }}
                          className="block text-left text-sm font-bold text-slate-900 hover:underline"
                        >
                          {d.prop.address}
                        </button>
                        <div className="mt-1 flex flex-wrap gap-1">
                          <span className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${bucketClasses(d.decision_bucket)}`}>
                            {d.decision_bucket}
                          </span>
                          <span className={`rounded border px-1.5 py-0.5 text-[10px] font-medium ${trackClasses(d.best_track || d.diag_track)}`}>
                            {d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track)}
                          </span>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => onRemove(d.id)}
                        className="rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                        title="Remove from comparison"
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((row) => {
                const winner = bestIdx(row)
                return (
                  <tr key={row.label} className="hover:bg-slate-50/60">
                    <td className="sticky left-0 bg-white px-4 py-2.5 text-xs font-semibold text-slate-600">
                      {row.label}
                    </td>
                    {row.values.map((val, i) => (
                      <td
                        key={`${row.label}-${items[i].id}`}
                        className={`border-l border-slate-100 px-4 py-2.5 font-mono text-xs tabular-nums ${
                          winner === i
                            ? 'bg-emerald-50/70 font-bold text-emerald-900'
                            : 'text-slate-800'
                        }`}
                      >
                        {val}
                      </td>
                    ))}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
