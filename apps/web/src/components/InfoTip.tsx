import { Info, X } from 'lucide-react'
import { useState } from 'react'
import { createPortal } from 'react-dom'

export const INFO_GLOSSARY = {
  score: {
    title: 'Deal Score (0–100)',
    summary:
      'Ranks each property under its strongest strategy (Buy & Hold, Flip, or BRRRR), then adjusts for how reliable the listing data is.',
    detail: 'Higher scores clear minimum safety checks with stronger returns and cleaner inputs.',
  },
  data_trust: {
    title: 'Data Trust',
    summary:
      'Measures how complete and realistic the listing inputs look — source quality, verified residential ZIP, and realistic rent & ARV vs. local benchmarks.',
    detail: 'Low-trust listings are nudged down so noisy or incomplete data cannot sneak to #1.',
  },
  arv: {
    title: 'ARV (After-Repair Value)',
    summary:
      'Estimated resale value once renovations are complete.',
    detail: 'DealLens applies a conservative check automatically so optimistic estimates do not overstate profit.',
  },
  mo_cf: {
    title: 'Monthly Cash Flow',
    summary:
      'Estimated money left over each month after the mortgage, local property taxes, insurance, vacancy, maintenance, CapEx, HOA, and property management.',
  },
  coc: {
    title: 'Cash-on-Cash Return',
    summary:
      'Yearly net rental cash flow divided by the actual upfront cash you invest (down payment, closing costs, and repairs).',
  },
  dscr: {
    title: 'DSCR (Debt Coverage)',
    summary:
      'Operating income divided by annual loan payments. At 1.20x or higher, rent comfortably covers the loan with a safety cushion.',
  },
  net_profit: {
    title: 'Est. Flip Profit',
    summary:
      'Estimated net profit after purchase price, rehab (including a contingency buffer), holding costs, financing, and resale fees.',
  },
  margin_arv: {
    title: 'Profit Margin (% of ARV)',
    summary:
      'Net flip profit as a share of resale value. Requiring at least 10% filters out expensive, thin-margin traps.',
  },
  odds_10pct: {
    title: 'Odds ≥10% Hurdle',
    summary:
      'Likelihood the flip still clears your minimum profit target across thousands of simulated rehab-overrun, resale-drop, and delay scenarios.',
  },
  cash_back: {
    title: 'BRRRR Cash Back',
    summary:
      'Share of your invested cash recovered at refinance.',
    detail: 'The refi loan is automatically capped so the property stays cash-flow positive afterward.',
  },
  conditional: {
    title: 'Conditional Pick',
    summary:
      'Strong numbers on paper, but a flagged item (like missing HOA dues or an unverified feed) should be confirmed before making an offer.',
  },
  zcta_gate: {
    title: 'Residential ZIP Filter',
    summary:
      'Checks every ZIP code against official 2026 U.S. Census residential ZIP boundaries so synthetic or PO-Box-only listings are held back automatically.',
  },
  adjusted_arv: {
    title: 'Conservative ARV',
    summary:
      'When a listing claims an unusually wide spread, DealLens trims optimistic upside toward typical market spreads to help prevent overpaying.',
  },
  mao: {
    title: 'Max Offer (MAO)',
    summary:
      'Highest purchase price you can offer and still clear your minimum flip profit target under current assumptions.',
  },
  stress_test: {
    title: 'Live Stress Test',
    summary:
      'Re-runs the deal with tougher numbers — like +20% rehab costs or −10% ARV — so you can see immediately whether it still holds up.',
  },
} as const

export type InfoKey = keyof typeof INFO_GLOSSARY

interface InfoTipProps {
  topic: InfoKey
  className?: string
  label?: string
}

export function InfoTip({ topic, className = '', label }: InfoTipProps) {
  const [open, setOpen] = useState(false)
  const item = INFO_GLOSSARY[topic]

  return (
    <>
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation()
          setOpen(true)
        }}
        aria-label={label || `Explain ${item.title}`}
        title={item.title}
        className={`inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-slate-400 transition hover:bg-slate-200/70 hover:text-slate-700 focus:outline-none focus:ring-2 focus:ring-slate-300 ${className}`}
      >
        <Info className="h-3.5 w-3.5" />
      </button>

      {open &&
        typeof document !== 'undefined' &&
        createPortal(
          <div
            className="fixed inset-0 z-[100] flex items-end justify-center bg-slate-900/40 sm:items-center sm:p-4"
            onClick={(e) => {
              e.stopPropagation()
              setOpen(false)
            }}
            role="dialog"
            aria-modal="true"
            aria-labelledby={`infotip-${topic}`}
          >
            <div
              className="w-full max-w-sm rounded-t-2xl border border-slate-200 bg-white p-5 shadow-2xl sm:rounded-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-2">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-100 text-slate-700">
                    <Info className="h-4 w-4" />
                  </span>
                  <h3 id={`infotip-${topic}`} className="text-sm font-bold text-slate-900">
                    {item.title}
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  aria-label="Close info"
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <p className="mt-3 text-sm leading-relaxed text-slate-700">{item.summary}</p>
              {'detail' in item && item.detail && (
                <p className="mt-2 rounded-lg bg-slate-50 px-3 py-2 text-xs leading-relaxed text-slate-600">
                  {item.detail}
                </p>
              )}

              <button
                type="button"
                onClick={() => setOpen(false)}
                className="mt-4 inline-flex h-10 w-full items-center justify-center rounded-xl bg-slate-900 text-xs font-semibold text-white transition hover:bg-slate-800"
              >
                Got it
              </button>
            </div>
          </div>,
          document.body,
        )}
    </>
  )
}
