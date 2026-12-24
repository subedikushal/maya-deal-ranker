import { CheckCircle2, ShieldCheck, X } from 'lucide-react'

interface MethodologyModalProps {
  open: boolean
  onClose: () => void
}

export function MethodologyModal({ open, onClose }: MethodologyModalProps) {
  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/45 sm:items-center sm:p-4" onClick={onClose}>
      <div
        className="flex max-h-[92vh] w-full max-w-3xl flex-col overflow-hidden rounded-t-2xl bg-white shadow-2xl sm:rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-4 py-3.5 sm:items-center sm:px-5 sm:py-4">
          <div className="flex min-w-0 items-start gap-2 sm:items-center">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 sm:mt-0" />
            <div className="min-w-0">
              <h2 className="text-base font-bold leading-snug text-slate-900">Math, Formal Proofs & 52-Week Benchmark</h2>
              <p className="text-xs text-slate-500">BayesGate v2 — Bayesian Gated Multi-Track Underwriting Engine.</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close proofs modal"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5 text-sm text-slate-700">
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
            <p className="text-[11px] font-bold uppercase tracking-wide text-emerald-800">5-Second Summary</p>
            <p className="mt-1 text-xs leading-relaxed text-emerald-950 sm:text-sm">
              Across 52 simulated weeks (2,080 unseen listings), <strong>BayesGate v2</strong> cut blown-up flips in half vs. the 70% Rule (<strong>11.0%</strong> vs. 22.4%) and picked 8× fewer dead/corrupt listings (<strong>1.9%</strong> vs. 15.4%) while winning <strong>62.6%</strong> of picks.
            </p>
          </div>

          <section className="space-y-1.5">
            <h3 className="font-bold text-slate-900">1. Why Flip, Buy-and-Hold & BRRRR Cannot Share One Score</h3>
            <p className="text-xs leading-relaxed sm:text-sm">
              A flip maximizes short-duration resale profit margin and capital velocity (risk: ARV shortfall, rehab overrun, hold drag). A buy-and-hold maximizes sustainable monthly cash flow and DSCR (risk: taxes, insurance, HOA, vacancy). A BRRRR maximizes capital recycled at refi without creating a negative-cash-flow debt trap. Each track gets its own Stage-1 non-compensatory pass/fail gates and fixed IIA-safe utility anchors.
            </p>
          </section>

          <section className="space-y-1.5">
            <h3 className="font-bold text-slate-900">2. Why Unexplained Single Scores & Min-Max Fail</h3>
            <p className="text-xs leading-relaxed sm:text-sm">
              Batch min-max normalization violates Independence of Irrelevant Alternatives (IIA): adding one junk outlier listing stretches denominators and reshuffles the Top 3. In our 52-week stress test, adding a single decoy listing reversed the Top 3 for Min-Max Weighted Sum in <strong>48/52 weeks (92.3%)</strong> vs <strong>0/52 weeks (0.0%)</strong> for DealLens.
            </p>
          </section>

          <section className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 space-y-2">
            <div className="flex items-center gap-2 font-bold text-emerald-950">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              3. Formal Verification: 23 / 23 Obligations PASSED
            </div>
            <div className="grid grid-cols-1 gap-2 text-xs sm:grid-cols-3">
              <div className="rounded-lg bg-white p-3 border border-emerald-100">
                <p className="font-bold text-slate-900">13 / 13 Z3 SMT Proofs</p>
                <p className="mt-1 text-slate-600">Boundedness, gates, strict Pareto monotonicity, IIA invariance, BRRRR conservation & solvency, MAO exactness, Bayesian shrinkage & scale invariance (T13).</p>
              </div>
              <div className="rounded-lg bg-white p-3 border border-emerald-100">
                <p className="font-bold text-slate-900">5 / 5 SymPy Identities</p>
                <p className="mt-1 text-slate-600">Exact PV geometric sum, loan balance boundaries, CCIM leverage identity, variable-PM BER zero cash flow, and MAO symbolic derivatives.</p>
              </div>
              <div className="rounded-lg bg-white p-3 border border-emerald-100">
                <p className="font-bold text-slate-900">5 / 5 Hypothesis Suites</p>
                <p className="mt-1 text-slate-600">990 randomized/adversarial executions of real `engine.py` verifying zero NaN leaks, refinement identities, permutation invariance, and Brent roots.</p>
              </div>
            </div>
          </section>

          <section className="space-y-2">
            <h3 className="font-bold text-slate-900">4. 52-Week Latent Ground-Truth Oracle Simulation (2,080 Unseen Listings)</h3>
            <p className="text-xs text-slate-500">
              10 unseen U.S. metros · 4 macro regimes (Baseline, High-Rate 8.75%/12.5%, Downturn ARV −15%, Heavy Vendor Corruption 25%) · zero oracle leakage.
            </p>
            <div className="overflow-x-auto rounded-lg border border-slate-200">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 font-semibold text-slate-600">
                  <tr>
                    <th className="px-3 py-2">Ranker</th>
                    <th className="px-3 py-2 text-right">Win %</th>
                    <th className="px-3 py-2 text-right">Blowup %</th>
                    <th className="px-3 py-2 text-right">Dead/Corrupt</th>
                    <th className="px-3 py-2 text-right">Mean Val/Pick</th>
                    <th className="px-3 py-2 text-right">NDCG@3</th>
                    <th className="px-3 py-2 text-right">Regret/Wk</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono tabular-nums">
                  <tr className="bg-emerald-50/60 font-bold text-emerald-950">
                    <td className="px-3 py-2 font-sans">DealLens (BayesGate v2)</td>
                    <td className="px-3 py-2 text-right">62.6%</td>
                    <td className="px-3 py-2 text-right">11.0%</td>
                    <td className="px-3 py-2 text-right">1.9%</td>
                    <td className="px-3 py-2 text-right">$52,450</td>
                    <td className="px-3 py-2 text-right">0.703</td>
                    <td className="px-3 py-2 text-right">$34,465</td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 font-sans text-slate-700">Naive 70%-Rule</td>
                    <td className="px-3 py-2 text-right">56.4%</td>
                    <td className="px-3 py-2 text-right">22.4%</td>
                    <td className="px-3 py-2 text-right">15.4%</td>
                    <td className="px-3 py-2 text-right">$42,980</td>
                    <td className="px-3 py-2 text-right">0.554</td>
                    <td className="px-3 py-2 text-right">$66,301</td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 font-sans text-slate-700">Min-Max Weighted Sum</td>
                    <td className="px-3 py-2 text-right">53.2%</td>
                    <td className="px-3 py-2 text-right">17.9%</td>
                    <td className="px-3 py-2 text-right">10.9%</td>
                    <td className="px-3 py-2 text-right">$37,417</td>
                    <td className="px-3 py-2 text-right">0.467</td>
                    <td className="px-3 py-2 text-right">$86,915</td>
                  </tr>
                  <tr>
                    <td className="px-3 py-2 font-sans text-slate-700">Naive 1%-Rule</td>
                    <td className="px-3 py-2 text-right">32.0%</td>
                    <td className="px-3 py-2 text-right">34.6%</td>
                    <td className="px-3 py-2 text-right">10.9%</td>
                    <td className="px-3 py-2 text-right">−$2,029</td>
                    <td className="px-3 py-2 text-right">0.217</td>
                    <td className="px-3 py-2 text-right">$160,419</td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="text-[11px] text-slate-500">
              Paired Wilcoxon tests vs all 3 baselines: p ≤ 0.0005 on weekly total, p ≤ 4.88e-5 on regret & NDCG@3. Full verification and simulation reports are included with the project.
            </p>
          </section>
        </div>
      </div>
    </div>
  )
}
