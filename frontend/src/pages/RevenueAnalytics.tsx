import React, { useEffect, useState } from 'react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiFetch } from '../api/client';

export const RevenueAnalytics: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch('/analytics/revenue').then(setData);
  }, []);

  if (!data) return <div className="p-8 text-center text-slate-500">Loading revenue analytics...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Revenue Intelligence</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          24-month transactional trend ({data.data_classification}), segment MRR, and 6-month forecast
        </p>
      </div>

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <h3 className="font-semibold text-sm mb-4">Monthly Completed Transaction Revenue (2025–2026)</h3>
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data.monthly_revenue_trend}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis dataKey="year_month" tick={{ fontSize: 11 }} />
              <YAxis />
              <Tooltip />
              <Area type="monotone" dataKey="revenue" name="Monthly Revenue ($)" stroke="#0d9488" fill="#0d9488" fillOpacity={0.2} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <h3 className="font-semibold text-sm mb-4">Monthly Recurring Revenue (MRR) by Segment</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.revenue_by_segment}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="value_tier" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="mrr" name="MRR ($)" fill="#0284c7" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          <h3 className="font-semibold text-sm mb-4">6-Month MRR Forecast: No Action vs With Retention</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.forecasts}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                <XAxis dataKey="month" />
                <YAxis domain={['auto', 'auto']} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="no_action" name="No Action ($)" stroke="#e11d48" strokeWidth={2} />
                <Line type="monotone" dataKey="with_retention" name="With Retention ($)" stroke="#0d9488" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
