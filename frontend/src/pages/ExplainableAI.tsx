import React, { useEffect, useState } from 'react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch } from '../api/client';

export const ExplainableAI: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiFetch('/ml/models').then(setData);
  }, []);

  if (!data) return <div className="p-8 text-center text-slate-500">Loading model & SHAP diagnostics...</div>;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Explainable AI & Model Evaluation</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Selected Model: <strong>{data.selected_model}</strong> ({data.selection_criterion})
        </p>
      </div>

      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-800/70 text-xs uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Model</th>
              <th className="px-4 py-3">CV ROC-AUC</th>
              <th className="px-4 py-3">Test Accuracy</th>
              <th className="px-4 py-3">Precision</th>
              <th className="px-4 py-3">Recall</th>
              <th className="px-4 py-3">F1 Score</th>
              <th className="px-4 py-3">ROC-AUC</th>
              <th className="px-4 py-3">PR-AUC</th>
              <th className="px-4 py-3">Brier Score</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {data.models.map((m: any) => (
              <tr key={m.model_name} className={m.is_selected ? 'bg-teal-50/50 dark:bg-teal-950/20 font-semibold' : ''}>
                <td className="px-4 py-3">
                  {m.model_name} {m.is_selected && <span className="ml-1 text-[10px] px-1.5 py-0.5 rounded bg-teal-600 text-white">SELECTED</span>}
                </td>
                <td className="px-4 py-3">{m.cv_roc_auc}</td>
                <td className="px-4 py-3">{(m.accuracy * 100).toFixed(2)}%</td>
                <td className="px-4 py-3">{(m.precision * 100).toFixed(2)}%</td>
                <td className="px-4 py-3">{(m.recall * 100).toFixed(2)}%</td>
                <td className="px-4 py-3">{(m.f1_score * 100).toFixed(2)}%</td>
                <td className="px-4 py-3">{m.roc_auc}</td>
                <td className="px-4 py-3">{m.pr_auc}</td>
                <td className="px-4 py-3">{m.brier_score}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
        <h3 className="font-semibold text-sm mb-4">Global SHAP Feature Importance (Top Churn Drivers)</h3>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.global_shap_importance.slice(0, 10)} layout="vertical" margin={{ left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
              <XAxis type="number" />
              <YAxis dataKey="business_label" type="category" width={180} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="mean_abs_shap" name="Mean |SHAP Value|" fill="#0d9488" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <p className="text-xs text-slate-500 mt-3">{data.causal_disclaimer}</p>
      </div>
    </div>
  );
};
