import React, { useState } from 'react';
import { BarChart3, Brain, ShieldCheck, Sliders, Sparkles, TrendingUp } from 'lucide-react';
import { apiFetch, setToken } from '../api/client';

interface LandingPageProps {
  onAuthSuccess: (user: any) => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({ onAuthSuccess }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('demo@retenx.ai');
  const [password, setPassword] = useState('RetenxDemo2026!');
  const [fullName, setFullName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleDemo = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await apiFetch('/auth/demo', { method: 'POST' });
      setToken(res.access_token);
      localStorage.setItem('retenx_user', JSON.stringify(res.user));
      onAuthSuccess(res.user);
    } catch (err: any) {
      setError(err.message || 'Demo login failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const endpoint = mode === 'login' ? '/auth/login' : '/auth/register';
      const body = mode === 'login' ? { email, password } : { email, full_name: fullName, password };
      const res = await apiFetch(endpoint, { method: 'POST', body: JSON.stringify(body) });
      setToken(res.access_token);
      localStorage.setItem('retenx_user', JSON.stringify(res.user));
      onAuthSuccess(res.user);
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-teal-950 text-white flex flex-col">
      <header className="max-w-7xl w-full mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-teal-500 flex items-center justify-center text-slate-950 font-bold shadow-lg shadow-teal-500/20">
            <BarChart3 className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">RETENX</h1>
            <p className="text-xs text-teal-400">Customer Intelligence & Revenue Optimization</p>
          </div>
        </div>
        <button
          onClick={handleDemo}
          disabled={loading}
          className="px-4 py-2 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-sm transition-colors shadow-lg shadow-teal-500/25"
        >
          {loading ? 'Launching...' : '1-Click Demo Access'}
        </button>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto px-6 py-10 grid lg:grid-cols-12 gap-10 items-center">
        <div className="lg:col-span-7 space-y-6">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-teal-500/10 border border-teal-500/30 text-teal-300 text-xs font-medium">
            <Sparkles className="w-3.5 h-3.5" /> Enterprise Decision-Support Platform
          </span>
          <h2 className="text-4xl md:text-5xl font-extrabold leading-tight tracking-tight">
            Turn Churn Risk Into <span className="text-teal-400">Protected Revenue</span>
          </h2>
          <p className="text-slate-300 text-lg max-w-2xl leading-relaxed">
            RETENX unifies customer behavioral analytics, XGBoost churn forecasting, SHAP explainability,
            and SciPy MILP budget optimization into one executive platform.
          </p>

          <div className="grid sm:grid-cols-2 gap-4 pt-2">
            {[
              { icon: TrendingUp, title: 'Customer & Revenue Intel', desc: '105,000+ transactional records, RFM segments & cohort tracking' },
              { icon: Brain, title: 'Explainable ML (SHAP)', desc: 'Logistic Regression, Random Forest & XGBoost with driver attribution' },
              { icon: Sliders, title: 'MILP Budget Optimizer', desc: 'Constrained SciPy optimization across Conservative, Balanced & Aggressive plans' },
              { icon: ShieldCheck, title: 'Grounded RETENX AI', desc: 'Gemini API + offline SQL analytical assistant with zero fabricated metrics' },
            ].map((f) => (
              <div key={f.title} className="p-4 rounded-xl bg-slate-900/70 border border-slate-800">
                <f.icon className="w-5 h-5 text-teal-400 mb-2" />
                <h3 className="font-semibold text-sm text-white">{f.title}</h3>
                <p className="text-xs text-slate-400 mt-1">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl">
            <div className="flex gap-2 mb-6 bg-slate-950 p-1 rounded-lg">
              <button
                onClick={() => setMode('login')}
                className={`flex-1 py-2 rounded-md text-sm font-medium transition-colors ${
                  mode === 'login' ? 'bg-teal-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                Sign In
              </button>
              <button
                onClick={() => setMode('register')}
                className={`flex-1 py-2 rounded-md text-sm font-medium transition-colors ${
                  mode === 'register' ? 'bg-teal-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                Create Account
              </button>
            </div>

            {error && (
              <div className="mb-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              {mode === 'register' && (
                <div>
                  <label className="block text-xs text-slate-400 mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Alex Morgan"
                    className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-teal-500"
                  />
                </div>
              )}
              <div>
                <label className="block text-xs text-slate-400 mb-1">Email Address</label>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-teal-500"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Password</label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-3 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-sm text-white focus:outline-none focus:border-teal-500"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 rounded-lg bg-teal-500 hover:bg-teal-400 text-slate-950 font-semibold text-sm transition-colors"
              >
                {loading ? 'Authenticating...' : mode === 'login' ? 'Sign In to Dashboard' : 'Register & Enter'}
              </button>
            </form>

            <div className="mt-5 pt-5 border-t border-slate-800 text-center">
              <button
                onClick={handleDemo}
                disabled={loading}
                className="w-full py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-teal-300 font-medium text-sm transition-colors"
              >
                Instant Demo Login (No Credentials Needed)
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
};
