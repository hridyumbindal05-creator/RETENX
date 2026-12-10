import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch } from '../api/client';

export const CampaignAnalytics: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch('/analytics/campaigns').then(setData);
  }, []);

  if (!data) return <div className="p-8 text-center text-slate-500">Loading campaign analytics...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Campaign Analytics</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          {data.data_classification} — Retention campaign spend, response rates, and simulated ROI
        </p>
      </div>

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <h3 className="font-semibold text-sm mb-4">Simulated Campaign ROI (%) Comparison</h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.campaigns}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="campaign_name" tick={{ fontSize: 11 }} />
              <YAxis unit="%" />
              <Tooltip />
              <Bar dataKey="roi_pct" name="Simulated ROI (%)" fill="#0d9488" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Campaign</th>
              <th className="px-4 py-3">Strategy</th>
              <th className="px-4 py-3">Targeted</th>
              <th className="px-4 py-3">Responses</th>
              <th className="px-4 py-3">Retained</th>
              <th className="px-4 py-3">Spend</th>
              <th className="px-4 py-3">Simulated Saved</th>
              <th className="px-4 py-3">ROI %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {data.campaigns.map((c: any) => (
              <tr key={c.campaign_id}>
                <td className="px-4 py-3 font-medium">{c.campaign_name}</td>
                <td className="px-4 py-3">{c.strategy_type}</td>
                <td className="px-4 py-3">{c.targeted}</td>
                <td className="px-4 py-3">{c.responses}</td>
                <td className="px-4 py-3">{c.retained}</td>
                <td className="px-4 py-3">${c.actual_spend}</td>
                <td className="px-4 py-3 text-teal-600 font-semibold">${c.simulated_revenue_saved}</td>
                <td className="px-4 py-3 font-bold">{c.roi_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
