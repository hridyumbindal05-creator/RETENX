import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch } from '../api/client';

export const StrategySimulator: React.FC = () => {
  const [params, setParams] = useState({
    scenario_name: 'Q1 Balanced Retention',
    strategy_type: 'Balanced',
    budget: 15000,
    targeting_threshold: 0.40,
    cost_per_customer: 25,
    assumed_success_rate: 0.35,
    discount_pct: 15,
    clv_horizon_months: 12,
    save_scenario: true,
  });
  const [simResult, setSimResult] = useState<any>(null);
  const [comparison, setComparison] = useState<any>(null);
  const [scenarios, setScenarios] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const loadComparison = async (budgetVal: number) => {
    const [cmp, sc] = await Promise.all([
      apiFetch(`/optimization/compare?budget=${budgetVal}&horizon_months=${params.clv_horizon_months}`),
      apiFetch('/optimization/scenarios'),
    ]);
    setComparison(cmp);
    setScenarios(sc);
  };

  useEffect(() => {
    loadComparison(params.budget);
  }, []);

  const runSimulation = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch('/optimization/simulate', {
        method: 'POST',
        body: JSON.stringify(params),
      });
      setSimResult(res);
      await loadComparison(params.budget);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Retention Strategy Simulator & MILP Optimizer</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Constrained SciPy Mixed-Integer Linear Programming allocation across high-risk customers
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={runSimulation} className="lg:col-span-5 p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <h3 className="font-semibold text-sm">Simulation Parameters</h3>
          <div className="space-y-3 text-xs">
            <div>
              <label className="block text-slate-500 mb-1">Scenario Name</label>
              <input
                type="text"
                value={params.scenario_name}
                onChange={(e) => setParams({ ...params, scenario_name: e.target.value })}
                className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-slate-500 mb-1">Budget ($)</label>
                <input
                  type="number"
                  value={params.budget}
                  onChange={(e) => setParams({ ...params, budget: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
              <div>
                <label className="block text-slate-500 mb-1">Cost / Customer ($)</label>
                <input
                  type="number"
                  value={params.cost_per_customer}
                  onChange={(e) => setParams({ ...params, cost_per_customer: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
              <div>
                <label className="block text-slate-500 mb-1">Churn Threshold (0-1)</label>
                <input
                  type="number"
                  step="0.05"
                  min="0.05"
                  max="0.95"
                  value={params.targeting_threshold}
                  onChange={(e) => setParams({ ...params, targeting_threshold: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
              <div>
                <label className="block text-slate-500 mb-1">Assumed Success (0-1)</label>
                <input
                  type="number"
                  step="0.05"
                  min="0.05"
                  max="0.95"
                  value={params.assumed_success_rate}
                  onChange={(e) => setParams({ ...params, assumed_success_rate: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
              <div>
                <label className="block text-slate-500 mb-1">Discount (%)</label>
                <input
                  type="number"
                  value={params.discount_pct}
                  onChange={(e) => setParams({ ...params, discount_pct: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
              <div>
                <label className="block text-slate-500 mb-1">Horizon (Months)</label>
                <input
                  type="number"
                  value={params.clv_horizon_months}
                  onChange={(e) => setParams({ ...params, clv_horizon_months: Number(e.target.value) })}
                  className="w-full px-3 py-2 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
            </div>
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-teal-600 hover:bg-teal-500 text-white font-semibold text-sm"
          >
            {loading ? 'Optimizing...' : 'Run MILP Optimization'}
          </button>
        </form>

        <div className="lg:col-span-7 p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <h3 className="font-semibold text-sm">Optimization Output</h3>
          {simResult ? (
            <div className="grid sm:grid-cols-3 gap-4">
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Customers Targeted</p>
                <p className="text-xl font-bold">{simResult.customers_targeted} / {simResult.eligible_customers}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Expected Revenue Recovered</p>
                <p className="text-xl font-bold text-teal-600">${simResult.expected_revenue_recovered.toLocaleString()}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Simulated ROI</p>
                <p className="text-xl font-bold text-sky-600">{simResult.roi_pct}%</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Campaign Spend</p>
                <p className="text-lg font-semibold">${simResult.campaign_expenditure.toLocaleString()}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Net Contribution</p>
                <p className="text-lg font-semibold">${simResult.net_incremental_contribution.toLocaleString()}</p>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800">
                <p className="text-xs text-slate-500">Break-Even Retention</p>
                <p className="text-lg font-semibold">{(simResult.break_even_retention_rate * 100).toFixed(2)}%</p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-slate-400">Run the MILP optimizer to inspect optimal customer targeting and break-even metrics.</p>
          )}
          {simResult && <p className="text-xs text-slate-500">{simResult.assumption_note}</p>}
        </div>
      </div>

      {comparison && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h3 className="font-semibold text-sm mb-3">Conservative vs Balanced vs Aggressive Strategy</h3>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={comparison.strategies}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="strategy_name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="expected_revenue_recovered" name="Recovered ($)" fill="#0d9488" />
                  <Bar dataKey="net_incremental_contribution" name="Net Contribution ($)" fill="#0284c7" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h3 className="font-semibold text-sm mb-3">Sensitivity Analysis (Success Rate vs ROI %)</h3>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={comparison.sensitivity_analysis}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="assumed_success_rate_pct" unit="%" />
                  <YAxis unit="%" />
                  <Tooltip />
                  <Line type="monotone" dataKey="roi_pct" name="Simulated ROI (%)" stroke="#0d9488" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {scenarios.length > 0 && (
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <h3 className="font-semibold text-sm mb-3">Your Saved Scenarios</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="text-slate-500 uppercase border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2">Scenario</th>
                  <th className="py-2">Strategy</th>
                  <th className="py-2">Budget</th>
                  <th className="py-2">Targeted</th>
                  <th className="py-2">Recovered</th>
                  <th className="py-2">ROI %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {scenarios.map((s) => (
                  <tr key={s.scenario_id}>
                    <td className="py-2 font-medium">{s.scenario_name}</td>
                    <td className="py-2">{s.strategy_type}</td>
                    <td className="py-2">${s.budget.toLocaleString()}</td>
                    <td className="py-2">{s.customers_targeted}</td>
                    <td className="py-2">${s.expected_revenue_recovered.toLocaleString()}</td>
                    <td className="py-2">{s.expected_roi_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
