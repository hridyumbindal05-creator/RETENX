import React, { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch } from '../api/client';

export const ChurnPrediction: React.FC = () => {
  const [form, setForm] = useState({
    call_failure: 3,
    complains: 1,
    subscription_length: 14,
    charge_amount: 2,
    seconds_of_use: 2400,
    frequency_of_use: 42,
    frequency_of_sms: 18,
    distinct_called_numbers: 15,
    age_group: 3,
    tariff_plan: 1,
    status: 1,
    age: 34,
    customer_value: 320,
  });
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const handlePredict = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await apiFetch('/ml/predict', {
        method: 'POST',
        body: JSON.stringify(form),
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  const updateField = (key: string, val: number) => {
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Live Churn Prediction</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Score an individual subscriber using the trained XGBoost pipeline with real-time SHAP attribution
        </p>
      </div>

      <div className="grid lg:grid-cols-12 gap-6">
        <form onSubmit={handlePredict} className="lg:col-span-5 p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-4">
          <h3 className="font-semibold text-sm">Subscriber Feature Inputs</h3>
          <div className="grid grid-cols-2 gap-3 text-xs">
            {[
              { key: 'subscription_length', label: 'Tenure (Months)' },
              { key: 'call_failure', label: 'Call Failures' },
              { key: 'seconds_of_use', label: 'Seconds of Use' },
              { key: 'frequency_of_use', label: 'Call Frequency' },
              { key: 'frequency_of_sms', label: 'SMS Frequency' },
              { key: 'distinct_called_numbers', label: 'Distinct Contacts' },
              { key: 'customer_value', label: 'Customer Value' },
              { key: 'age', label: 'Age' },
            ].map((f) => (
              <div key={f.key}>
                <label className="block text-slate-500 mb-1">{f.label}</label>
                <input
                  type="number"
                  value={(form as any)[f.key]}
                  onChange={(e) => updateField(f.key, Number(e.target.value))}
                  className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
                />
              </div>
            ))}

            <div>
              <label className="block text-slate-500 mb-1">Complaint Recorded</label>
              <select
                value={form.complains}
                onChange={(e) => updateField('complains', Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value={0}>No (0)</option>
                <option value={1}>Yes (1)</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Tariff Plan</label>
              <select
                value={form.tariff_plan}
                onChange={(e) => updateField('tariff_plan', Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value={1}>Pay-As-You-Go</option>
                <option value={2}>Contractual</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Account Status</label>
              <select
                value={form.status}
                onChange={(e) => updateField('status', Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900"
              >
                <option value={1}>Active</option>
                <option value={2}>Non-Active</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-500 mb-1">Charge Tier (0-9)</label>
              <input
                type="number"
                min={0}
                max={9}
                value={form.charge_amount}
                onChange={(e) => updateField('charge_amount', Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded border border-slate-300 dark:border-slate-700 bg-transparent"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-teal-600 hover:bg-teal-500 text-white font-semibold text-sm"
          >
            {loading ? 'Scoring...' : 'Predict Churn & Explain'}
          </button>
        </form>

        <div className="lg:col-span-7 p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
          {!result ? (
            <div className="h-full flex items-center justify-center text-sm text-slate-400">
              Adjust subscriber attributes and click "Predict Churn & Explain" to view probability and SHAP drivers.
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex items-center justify-between p-4 rounded-xl bg-slate-50 dark:bg-slate-800/70">
                <div>
                  <p className="text-xs text-slate-500">Predicted Churn Probability</p>
                  <p className="text-3xl font-extrabold text-teal-600 dark:text-teal-400">{result.churn_probability_pct}%</p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-slate-500">Risk Classification</p>
                  <span className="inline-block mt-1 px-3 py-1 rounded-full text-xs font-bold bg-amber-500/20 text-amber-600 dark:text-amber-400">
                    {result.risk_tier} Risk
                  </span>
                </div>
              </div>

              <p className="text-sm text-slate-600 dark:text-slate-300">{result.business_summary}</p>

              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={result.contributions.slice(0, 8)} layout="vertical" margin={{ left: 40 }}>
                    <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
                    <XAxis type="number" />
                    <YAxis dataKey="business_label" type="category" width={150} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="shap_contribution" name="SHAP Impact">
                      {result.contributions.slice(0, 8).map((entry: any, index: number) => (
                        <Cell key={index} fill={entry.shap_contribution > 0 ? '#e11d48' : '#0d9488'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
