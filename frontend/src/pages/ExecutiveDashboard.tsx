import React, { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AlertTriangle, DollarSign, ShieldAlert, TrendingUp, Users } from 'lucide-react';
import { apiFetch } from '../api/client';

const COLORS = ['#0d9488', '#0284c7', '#f59e0b', '#e11d48'];

export const ExecutiveDashboard: React.FC = () => {
  const [valueTier, setValueTier] = useState('All');
  const [tariffPlan, setTariffPlan] = useState('All');
  const [overview, setOverview] = useState<any>(null);
  const [churnData, setChurnData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError('');
      try {
        const params = new URLSearchParams();
        if (valueTier !== 'All') params.set('value_tier', valueTier);
        if (tariffPlan !== 'All') params.set('tariff_plan', tariffPlan);

        const [ov, ch] = await Promise.all([
          apiFetch(`/analytics/overview?${params.toString()}`),
          apiFetch('/analytics/churn'),
        ]);
        if (active) {
          setOverview(ov);
          setChurnData(ch);
        }
      } catch (err: any) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    };
    load();
    return () => {
      active = false;
    };
  }, [valueTier, tariffPlan]);

  if (loading) {
    return <div className="p-8 text-center text-slate-500">Loading executive intelligence...</div>;
  }
  if (error) {
    return <div className="p-4 rounded-lg bg-rose-50 text-rose-700 border border-rose-200">{error}</div>;
  }

  const k = overview.kpis;
  const kpiCards = [
    { label: 'Total Customers', value: k.total_customers.toLocaleString(), sub: `${k.active_customers.toLocaleString()} Active`, icon: Users, color: 'text-teal-600' },
    { label: 'Churn Rate', value: `${k.churn_rate_pct}%`, sub: `Retention: ${k.retention_rate_pct}%`, icon: AlertTriangle, color: 'text-rose-600' },
    { label: 'Active MRR (Demo)', value: `$${k.monthly_recurring_revenue.toLocaleString()}`, sub: `ARPU: $${k.arpu} | CLV: $${k.estimated_clv}`, icon: DollarSign, color: 'text-sky-600' },
    { label: '6M Revenue at Risk', value: `$${k.expected_revenue_at_risk.toLocaleString()}`, sub: `${k.high_risk_customers} High/Critical Risk`, icon: ShieldAlert, color: 'text-amber-600' },
    { label: 'Retention Opportunity', value: `$${k.estimated_retention_opportunity.toLocaleString()}`, sub: 'At 35% simulated effectiveness', icon: TrendingUp, color: 'text-emerald-600' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Executive Overview</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time customer health (UCI Iranian Churn) & synthetic subscription revenue layer
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            value={valueTier}
            onChange={(e) => setValueTier(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          >
            <option value="All">All Value Tiers</option>
            <option value="Platinum">Platinum</option>
            <option value="Gold">Gold</option>
            <option value="Silver">Silver</option>
            <option value="Bronze">Bronze</option>
          </select>

          <select
            value={tariffPlan}
            onChange={(e) => setTariffPlan(e.target.value)}
            className="px-3 py-2 rounded-lg border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm"
          >
            <option value="All">All Tariff Plans</option>
            <option value="1">Pay-As-You-Go</option>
            <option value="2">Contractual</option>
          </select>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">{c.label}</span>
                <Icon className={`w-4 h-4 ${c.color}`} />
              </div>
              <p className="text-2xl font-bold mt-2">{c.value}</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">{c.sub}</p>
            </div>
          );
        })}
      </div>

      {/* Charts Row */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <h3 className="font-semibold text-sm mb-4">Churn Rate (%) by Customer Value Tier</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={churnData.churn_by_segment}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.2} />
                <XAxis dataKey="value_tier" />
                <YAxis unit="%" />
                <Tooltip />
                <Bar dataKey="churn_rate_pct" name="Churn Rate (%)" fill="#0d9488" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <h3 className="font-semibold text-sm mb-4">Predicted Risk Tier Distribution</h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={churnData.risk_tier_distribution}
                  dataKey="customers"
                  nameKey="risk_tier"
                  cx="50%"
                  cy="50%"
                  outerRadius={85}
                  label={({ risk_tier, customers }) => `${risk_tier}: ${customers}`}
                >
                  {churnData.risk_tier_distribution.map((_: any, idx: number) => (
                    <Cell key={idx} fill={COLORS[idx % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Grounded Management Recommendations */}
      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
        <h3 className="font-semibold text-base mb-3">Actionable Management Recommendations</h3>
        <div className="grid md:grid-cols-3 gap-4">
          {overview.recommendations.map((rec: any) => (
            <div key={rec.id} className="p-4 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-teal-600 dark:text-teal-400">{rec.category}</span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400">
                  {rec.priority}
                </span>
              </div>
              <h4 className="font-semibold text-sm">{rec.title}</h4>
              <p className="text-xs text-slate-600 dark:text-slate-300 mt-1.5">{rec.rationale}</p>
              <p className="text-[11px] text-slate-400 mt-2">Source: {rec.data_grounding}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
