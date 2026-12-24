import { X } from 'lucide-react'
import {
  bucketClasses,
  dataTrustLabel,
  fmtMult,
  fmtPct,
  fmtUSD,
  friendlyFlagReason,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { RankedListing } from '../types'

interface CompareDrawerProps {
  open: boolean
  items: RankedListing[]
  sourceLabel?: string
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

export function CompareDrawer({ open, items, sourceLabel, onClose, onInspect, onRemove }: CompareDrawerProps) {
  if (!open) return null

  const rows: CompareRow[] = [
    {
      label: 'Status / Track',
      values: items.map(
        (d) =>
          `${d.decision_bucket === 'QUARANTINED' ? 'BLOCKED' : d.decision_bucket} · ${
            d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track)
          }`,
      ),
    },
    {
      label: 'Final Score (0–100)',
      values: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score.toFixed(1) : '—')),
      raws: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score : null)),
      better: 'high',
    },
    {
      label: 'Data Trust',
      values: items.map((d) => `${Math.round(d.dq.confidence_C * 100)}% · ${dataTrustLabel(d.dq.confidence_C)}`),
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
      label: 'Rehab Est.',
      values: items.map((d) => fmtUSD(d.prop.repair_estimate)),
      raws: items.map((d) => d.prop.repair_estimate),
      better: 'low',
    },
    {
      label: 'Est. ARV',
      values: items.map((d) => fmtUSD(d.verified_arv ?? d.prop.arv_estimate)),
      raws: items.map((d) => d.verified_arv ?? d.prop.arv_estimate),
      better: 'high',
    },
    {
      label: 'Monthly Rent',
      values: items.map((d) => {
        const r = d.verified_rent ?? d.prop.rent_estimate_monthly
        return r ? `${fmtUSD(r)}/mo` : '—'
      }),
      raws: items.map((d) => d.verified_rent ?? d.prop.rent_estimate_monthly),
      better: 'high',
    },
    {
      label: 'Adjusted ARV',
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
      label: 'Flip Odds ≥10%',
      values: items.map((d) => fmtPct(d.mc.flip?.p_clear_hurdle, 1)),
      raws: items.map((d) => d.mc.flip?.p_clear_hurdle ?? null),
      better: 'high',
    },
    {
      label: 'Flip Low Case (P10)',
      values: items.map((d) => fmtUSD(d.mc.flip?.nfp_p10)),
      raws: items.map((d) => d.mc.flip?.nfp_p10 ?? null),
      better: 'high',
    },
    {
      label: 'Max Offer (MAO)',
      values: items.map((d) => fmtUSD(d.flip?.mao)),
    },
    {
      label: 'Monthly Cash Flow',
      values: items.map((d) => fmtUSD(d.bh?.cf_mo)),
      raws: items.map((d) => d.bh?.cf_mo ?? null),
      better: 'high',
    },
    {
      label: 'Cash-on-Cash',
      values: items.map((d) => fmtPct(d.bh?.coc, 1)),
      raws: items.map((d) => d.bh?.coc ?? null),
      better: 'high',
    },
    {
      label: 'Cap Rate (All-In)',
      values: items.map((d) => fmtPct(d.bh?.cap_all_in, 1)),
      raws: items.map((d) => d.bh?.cap_all_in ?? null),
      better: 'high',
    },
    {
      label: 'Debt Cover (DSCR)',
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
      label: 'BRRRR Cash Back',
      values: items.map((d) => fmtPct(d.brrrr?.cap_recov_pct, 1)),
      raws: items.map((d) => d.brrrr?.cap_recov_pct ?? null),
      better: 'high',
    },
    {
      label: 'ARV Drop Cushion',
      values: items.map((d) => fmtPct(d.breakevens?.flip_be_arv_cushion_pct, 1)),
      raws: items.map((d) => d.breakevens?.flip_be_arv_cushion_pct ?? null),
      better: 'high',
    },
    {
      label: 'Rent Drop Cushion',
      values: items.map((d) => fmtPct(d.breakevens?.bh_be_rent_cushion_pct, 1)),
      raws: items.map((d) => d.breakevens?.bh_be_rent_cushion_pct ?? null),
      better: 'high',
    },
    {
      label: 'HOA Used (mo)',
      values: items.map((d) => `${fmtUSD(d.hoa_used)}${d.hoa_imputed ? ' (est.)' : ''}`),
    },
    {
      label: 'Data Notes',
      values: items.map((d) =>
        d.dq.flag_codes.length > 0
          ? d.dq.flag_codes.map((c) => friendlyFlagReason(c).split(' — ')[0]).join('; ')
          : 'Clean',
      ),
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
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5 sm:px-5 sm:py-4">
          <div>
            <h2 className="text-base font-bold text-slate-900">Side-by-Side Comparison</h2>
            <p className="text-xs text-slate-500">
              {sourceLabel ? `${sourceLabel} · ` : ''}{items.length} deals · Best value per row highlighted in green.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close comparison"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="overflow-auto">
          <table className="w-full min-w-[390px] border-collapse text-left text-xs sm:text-sm">
            <thead className="sticky top-0 z-10 bg-slate-50">
              <tr className="border-b border-slate-200">
                <th className="sticky left-0 z-20 w-28 bg-slate-50 px-2.5 py-2.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500 sm:w-44 sm:px-4 sm:py-3 sm:text-[11px]">
                  Metric
                </th>
                {items.map((d) => (
                  <th
                    key={d.id}
                    className="min-w-[132px] border-l border-slate-200 px-2.5 py-2.5 align-top sm:min-w-[170px] sm:px-4 sm:py-3"
                  >
                    <div className="flex items-start justify-between gap-1.5">
                      <div className="min-w-0">
                        <span className="font-mono text-[10px] text-slate-500 sm:text-[11px]">
                          #{d.rank_overall} · {d.id}
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            onClose()
                            onInspect(d.id)
                          }}
                          className="flex min-h-[40px] w-full items-center py-1.5 text-left text-xs font-bold leading-snug text-slate-900 hover:underline sm:text-sm"
                        >
                          <span className="truncate">{d.prop.address}</span>
                        </button>
                        <div className="mt-1 flex flex-wrap gap-1">
                          <span className={`rounded border px-1 py-0.5 text-[9px] font-semibold sm:px-1.5 sm:text-[10px] ${bucketClasses(d.decision_bucket)}`}>
                            {d.decision_bucket === 'QUARANTINED' ? 'BLOCKED' : d.decision_bucket}
                          </span>
                          <span className={`rounded border px-1 py-0.5 text-[9px] font-medium sm:px-1.5 sm:text-[10px] ${trackClasses(d.best_track || d.diag_track)}`}>
                            {d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track)}
                          </span>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => onRemove(d.id)}
                        className="shrink-0 rounded p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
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
                    <td className="sticky left-0 bg-white px-2.5 py-2 text-[11px] font-semibold text-slate-600 sm:px-4 sm:py-2.5 sm:text-xs">
                      {row.label}
                    </td>
                    {row.values.map((val, i) => (
                      <td
                        key={`${row.label}-${items[i].id}`}
                        className={`border-l border-slate-100 px-2.5 py-2 font-mono text-[11px] tabular-nums sm:px-4 sm:py-2.5 sm:text-xs ${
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
