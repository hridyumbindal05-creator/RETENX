import React, { useState } from 'react';
import { Download, FileSpreadsheet, FileText, Upload } from 'lucide-react';
import { apiFetch, downloadReport } from '../api/client';

export const ReportsAndUpload: React.FC = () => {
  const [uploadStatus, setUploadStatus] = useState('');
  const [downloading, setDownloading] = useState('');

  const handleDownload = async (fmt: 'pdf' | 'xlsx' | 'csv') => {
    setDownloading(fmt);
    try {
      await downloadReport(fmt);
    } finally {
      setDownloading('');
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    setUploadStatus('Uploading and validating...');
    try {
      const res = await apiFetch('/reports/upload-customers', {
        method: 'POST',
        body: formData,
      });
      setUploadStatus(`Success: Inserted ${res.rows_inserted} customer records isolated to user #${res.owner_user_id}.`);
    } catch (err: any) {
      setUploadStatus(`Error: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Reports & Data Upload</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Export executive deliverables (PDF, Excel, CSV) or upload custom subscriber cohorts
        </p>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        {[
          { fmt: 'pdf' as const, title: 'Executive PDF Report', desc: 'KPI summary, segment breakdown, and analytical disclaimers', icon: FileText },
          { fmt: 'xlsx' as const, title: 'Excel Analytics Workbook', desc: 'Multi-sheet KPIs, segments, and ML model comparison', icon: FileSpreadsheet },
          { fmt: 'csv' as const, title: 'Customer Risk CSV', desc: 'Full 3,150-customer scored risk & MRR export', icon: Download },
        ].map((r) => {
          const Icon = r.icon;
          return (
            <div key={r.fmt} className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 flex flex-col justify-between">
              <div>
                <Icon className="w-6 h-6 text-teal-600 mb-3" />
                <h3 className="font-semibold text-sm">{r.title}</h3>
                <p className="text-xs text-slate-500 mt-1">{r.desc}</p>
              </div>
              <button
                onClick={() => handleDownload(r.fmt)}
                disabled={downloading === r.fmt}
                className="mt-4 w-full py-2 rounded-lg bg-slate-900 dark:bg-teal-600 text-white text-xs font-semibold hover:opacity-90"
              >
                {downloading === r.fmt ? 'Generating...' : `Download ${r.fmt.toUpperCase()}`}
              </button>
            </div>
          );
        })}
      </div>

      <div className="p-6 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
        <div className="flex items-center gap-2">
          <Upload className="w-5 h-5 text-teal-600" />
          <h3 className="font-semibold text-sm">Upload Custom Customer CSV (User-Isolated)</h3>
        </div>
        <p className="text-xs text-slate-500">
          Required columns: <code>age, subscription_length, charge_amount, seconds_of_use, frequency_of_use, complains</code>
        </p>
        <input type="file" accept=".csv" onChange={handleUpload} className="block text-sm" />
        {uploadStatus && <p className="text-xs font-medium text-teal-600">{uploadStatus}</p>}
      </div>
    </div>
  );
};
