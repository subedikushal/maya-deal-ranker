import { X } from 'lucide-react'
import {
  dataTrustLabel,
  fmtMult,
  fmtPct,
  fmtUSD,
  friendlyFlagReason,
  trackClasses,
  trackLabel,
} from '../lib/format'
import type { RankedListing } from '../types'
import { InfoTip } from './InfoTip'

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
  tip?: React.ReactNode
  values: Array<string>
  raws?: Array<number | null>
  better?: 'high' | 'low'
}

export function CompareDrawer({ open, items, sourceLabel, onClose, onInspect, onRemove }: CompareDrawerProps) {
  if (!open) return null

  const rows: CompareRow[] = [
    {
      label: 'Best Strategy',
      values: items.map((d) => (d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track))),
    },
    {
      label: 'Deal Score',
      tip: <InfoTip topic="score" className="h-4 w-4" />,
      values: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score.toFixed(1) : '—')),
      raws: items.map((d) => (d.decision_bucket === 'PASS' ? d.final_score : null)),
      better: 'high',
    },
    {
      label: 'Data Trust',
      tip: <InfoTip topic="data_trust" className="h-4 w-4" />,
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
      tip: <InfoTip topic="arv" className="h-4 w-4" />,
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
      label: 'Est. Flip Profit',
      tip: <InfoTip topic="net_profit" className="h-4 w-4" />,
      values: items.map((d) => fmtUSD(d.flip?.nfp)),
      raws: items.map((d) => d.flip?.nfp ?? null),
      better: 'high',
    },
    {
      label: 'Monthly Cash Flow',
      tip: <InfoTip topic="mo_cf" className="h-4 w-4" />,
      values: items.map((d) => fmtUSD(d.bh?.cf_mo)),
      raws: items.map((d) => d.bh?.cf_mo ?? null),
      better: 'high',
    },
    {
      label: 'Cash-on-Cash',
      tip: <InfoTip topic="coc" className="h-4 w-4" />,
      values: items.map((d) => fmtPct(d.bh?.coc, 1)),
      raws: items.map((d) => d.bh?.coc ?? null),
      better: 'high',
    },
    {
      label: 'DSCR',
      tip: <InfoTip topic="dscr" className="h-4 w-4" />,
      values: items.map((d) => fmtMult(d.bh?.dscr_econ)),
      raws: items.map((d) => d.bh?.dscr_econ ?? null),
      better: 'high',
    },
    {
      label: 'Max Offer & Verify',
      tip: <InfoTip topic="mao" className="h-4 w-4" />,
      values: items.map((d) => {
        const note =
          d.dq.flag_codes.length > 0
            ? friendlyFlagReason(d.dq.flag_codes[0]).split(' — ')[0]
            : 'Clean data'
        return `${fmtUSD(d.flip?.mao)} · ${note}`
      }),
    },
  ]

  function bestIdx(row: CompareRow): number | null {
    if (!row.raws || !row.better) return null
    const valid = row.raws
      .map((v, i) => ({ v, i }))
      .filter((x): x is { v: number; i: number } => x.v !== null && !Number.isNaN(x.v))
    if (valid.length < 2) return null
    const target =
      row.better === 'high' ? Math.max(...valid.map((x) => x.v)) : Math.min(...valid.map((x) => x.v))
    const winners = valid.filter((x) => x.v === target)
    return winners.length === 1 ? winners[0].i : null
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 sm:items-center sm:p-4"
      onClick={onClose}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-5xl flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3.5 sm:px-5">
          <div>
            <h2 className="text-base font-bold text-slate-900">Compare Side by Side</h2>
            <p className="text-xs text-slate-500">
              {sourceLabel ? `${sourceLabel} · ` : ''}Best value per row highlighted in green.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close comparison"
            className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="overflow-auto">
          <table className="w-full min-w-[390px] border-collapse text-left text-xs sm:text-sm">
            <thead className="sticky top-0 z-10 bg-slate-50">
              <tr className="border-b border-slate-200">
                <th className="sticky left-0 z-20 w-28 bg-slate-50 px-3 py-2.5 text-[10px] font-semibold uppercase tracking-wide text-slate-500 sm:w-44 sm:px-4">
                  Metric
                </th>
                {items.map((d) => (
                  <th
                    key={d.id}
                    className="min-w-[132px] border-l border-slate-200 px-3 py-2.5 align-top sm:min-w-[170px] sm:px-4"
                  >
                    <div className="flex items-start justify-between gap-1">
                      <div className="min-w-0">
                        <span className="text-[10px] font-medium text-slate-500">
                          #{d.rank_overall} · {d.id}
                        </span>
                        <button
                          type="button"
                          onClick={() => {
                            onClose()
                            onInspect(d.id)
                          }}
                          className="block w-full truncate py-0.5 text-left text-xs font-bold text-slate-900 hover:underline sm:text-sm"
                        >
                          {d.prop.address}
                        </button>
                        <span
                          className={`mt-1 inline-flex rounded border px-1.5 py-0.5 text-[10px] font-semibold ${trackClasses(
                            d.best_track || d.diag_track,
                          )}`}
                        >
                          {d.best_track ? trackLabel(d.best_track) : trackLabel(d.diag_track)}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={() => onRemove(d.id)}
                        className="shrink-0 rounded-lg p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                        title="Remove from comparison"
                        aria-label={`Remove ${d.id}`}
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
                  <tr key={row.label} className="hover:bg-slate-50/50">
                    <td className="sticky left-0 bg-white px-3 py-2.5 text-[11px] font-semibold text-slate-600 sm:px-4 sm:text-xs">
                      <span className="inline-flex items-center gap-1">
                        <span>{row.label}</span>
                        {row.tip}
                      </span>
                    </td>
                    {row.values.map((val, i) => (
                      <td
                        key={`${row.label}-${items[i].id}`}
                        className={`border-l border-slate-100 px-3 py-2.5 text-[11px] tabular-nums sm:px-4 sm:text-xs ${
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
