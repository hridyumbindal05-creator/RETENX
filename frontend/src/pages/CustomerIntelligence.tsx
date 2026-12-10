import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Search, X } from 'lucide-react';
import { apiFetch } from '../api/client';

export const CustomerIntelligence: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [search, setSearch] = useState('');
  const [valueTier, setValueTier] = useState('All');
  const [riskTier, setRiskTier] = useState('All');
  const [page, setPage] = useState(1);
  const [selectedCust, setSelectedCust] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      try {
        const params = new URLSearchParams({ page: String(page), page_size: '15' });
        if (search) params.set('search', search);
        if (valueTier !== 'All') params.set('value_tier', valueTier);
        if (riskTier !== 'All') params.set('risk_tier', riskTier);
        const res = await apiFetch(`/analytics/customers?${params.toString()}`);
        if (active) setData(res);
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => { active = false; };
  }, [search, valueTier, riskTier, page]);

  const inspectCustomer = async (customerId: string) => {
    const res = await apiFetch(`/analytics/customer/${customerId}`);
    setSelectedCust(res);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Customer Intelligence</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Value segmentation, tenure cohort retention, and Customer 360 risk profiles
        </p>
      </div>

      {data && (
        <div className="grid lg:grid-cols-2 gap-6">
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h3 className="font-semibold text-sm mb-3">Cohort Retention (%) by Tenure Bucket</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.cohort_summary}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="tenure_bucket" />
                  <YAxis unit="%" />
                  <Tooltip />
                  <Bar dataKey="retention_pct" name="Retention (%)" fill="#0284c7" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
            <h3 className="font-semibold text-sm mb-3">Engagement Score by Value Tier</h3>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.segment_summary}>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                  <XAxis dataKey="value_tier" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="avg_eng" name="Avg Engagement Score" fill="#0d9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Filter Bar */}
      <div className="flex flex-wrap gap-3 items-center bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200 dark:border-slate-800">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            placeholder="Search Customer ID (e.g. CUST-00001)..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="w-full pl-9 pr-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-transparent text-sm"
          />
        </div>
        <select
          value={valueTier}
          onChange={(e) => { setValueTier(e.target.value); setPage(1); }}
          className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="All">All Value Tiers</option>
          <option value="Platinum">Platinum</option>
          <option value="Gold">Gold</option>
          <option value="Silver">Silver</option>
          <option value="Bronze">Bronze</option>
        </select>
        <select
          value={riskTier}
          onChange={(e) => { setRiskTier(e.target.value); setPage(1); }}
          className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
        >
          <option value="All">All Risk Tiers</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
      </div>

      {/* Table */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Customer ID</th>
              <th className="px-4 py-3">Value Tier</th>
              <th className="px-4 py-3">Plan</th>
              <th className="px-4 py-3">Tenure</th>
              <th className="px-4 py-3">MRR</th>
              <th className="px-4 py-3">Churn Prob</th>
              <th className="px-4 py-3">Risk Tier</th>
              <th className="px-4 py-3">6M At Risk</th>
              <th className="px-4 py-3">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {loading ? (
              <tr><td colSpan={9} className="p-6 text-center text-slate-500">Loading customers...</td></tr>
            ) : (
              data?.items.map((c: any) => (
                <tr key={c.customer_id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="px-4 py-3 font-medium">{c.customer_id}</td>
                  <td className="px-4 py-3">{c.value_tier}</td>
                  <td className="px-4 py-3">{c.tariff_plan}</td>
                  <td className="px-4 py-3">{c.subscription_length}m</td>
                  <td className="px-4 py-3">${c.mrr}</td>
                  <td className="px-4 py-3 font-semibold">{(c.churn_probability * 100).toFixed(1)}%</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                      c.risk_tier === 'Critical' ? 'bg-rose-100 text-rose-700' :
                      c.risk_tier === 'High' ? 'bg-amber-100 text-amber-700' :
                      c.risk_tier === 'Medium' ? 'bg-sky-100 text-sky-700' :
                      'bg-emerald-100 text-emerald-700'
                    }`}>
                      {c.risk_tier}
                    </span>
                  </td>
                  <td className="px-4 py-3">${c.expected_revenue_at_risk}</td>
                  <td className="px-4 py-3">
                    <button
                      onClick={() => inspectCustomer(c.customer_id)}
                      className="text-teal-600 hover:underline text-xs font-semibold"
                    >
                      Inspect SHAP
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {data && (
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Showing page {data.page} ({data.total} total records)</span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="px-3 py-1.5 rounded border border-slate-300 dark:border-slate-700 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page * 15 >= data.total}
              onClick={() => setPage((p) => p + 1)}
              className="px-3 py-1.5 rounded border border-slate-300 dark:border-slate-700 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}

      {/* Customer SHAP Modal */}
      {selectedCust && (
        <div className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl max-w-xl w-full p-6 space-y-4 border border-slate-200 dark:border-slate-700">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-lg">Customer Profile: {selectedCust.customer.customer_id}</h3>
              <button onClick={() => setSelectedCust(null)}><X className="w-5 h-5" /></button>
            </div>
            <p className="text-sm text-slate-600 dark:text-slate-300">{selectedCust.explanation.business_summary}</p>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {selectedCust.explanation.contributions.slice(0, 6).map((c: any) => (
                <div key={c.feature} className="flex items-center justify-between text-xs p-2 rounded bg-slate-50 dark:bg-slate-800">
                  <span>{c.business_label} (val: {c.feature_value})</span>
                  <span className={c.shap_contribution > 0 ? 'text-rose-600 font-semibold' : 'text-emerald-600 font-semibold'}>
                    {c.shap_contribution > 0 ? `+${c.shap_contribution}` : c.shap_contribution}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
