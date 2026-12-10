import React, { useState } from 'react';
import {
  Activity,
  BarChart3,
  Bot,
  Brain,
  DollarSign,
  FileSpreadsheet,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  Moon,
  Sliders,
  Sun,
  Users,
  X,
} from 'lucide-react';

export type PageId =
  | 'overview'
  | 'customers'
  | 'churn'
  | 'xai'
  | 'revenue'
  | 'simulator'
  | 'campaigns'
  | 'ai'
  | 'reports';

interface LayoutProps {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  user: { full_name: string; email: string; role: string };
  onLogout: () => void;
  darkMode: boolean;
  onToggleDark: () => void;
  children: React.ReactNode;
}

const NAV_ITEMS: { id: PageId; label: string; icon: React.ComponentType<any> }[] = [
  { id: 'overview', label: 'Executive Overview', icon: LayoutDashboard },
  { id: 'customers', label: 'Customer Intelligence', icon: Users },
  { id: 'churn', label: 'Churn Prediction', icon: Activity },
  { id: 'xai', label: 'Explainable AI', icon: Brain },
  { id: 'revenue', label: 'Revenue Analytics', icon: DollarSign },
  { id: 'simulator', label: 'Strategy Simulator', icon: Sliders },
  { id: 'campaigns', label: 'Campaign Analytics', icon: Megaphone },
  { id: 'ai', label: 'RETENX AI Assistant', icon: Bot },
  { id: 'reports', label: 'Reports & Upload', icon: FileSpreadsheet },
];

export const Layout: React.FC<LayoutProps> = ({
  activePage,
  onNavigate,
  user,
  onLogout,
  darkMode,
  onToggleDark,
  children,
}) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className={`min-h-screen flex ${darkMode ? 'dark bg-slate-950 text-slate-100' : 'bg-slate-50 text-slate-900'}`}>
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 bg-slate-900 text-slate-100 flex flex-col transition-transform duration-200 lg:static lg:translate-x-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-500 flex items-center justify-center text-slate-950 font-bold">
              <BarChart3 className="w-5 h-5" />
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-white">RETENX</span>
              <p className="text-[10px] text-teal-400 uppercase tracking-widest">Revenue Intel</p>
            </div>
          </div>
          <button className="lg:hidden text-slate-400" onClick={() => setMobileOpen(false)}>
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  setMobileOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  active
                    ? 'bg-teal-600/20 text-teal-300 border border-teal-500/30'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-400">Theme</span>
            <button
              onClick={onToggleDark}
              className="p-1.5 rounded-md bg-slate-800 hover:bg-slate-700 text-slate-200"
              title="Toggle Light/Dark Mode"
            >
              {darkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4" />}
            </button>
          </div>
          <div className="text-xs">
            <p className="font-semibold text-white truncate">{user.full_name}</p>
            <p className="text-slate-400 truncate">{user.email}</p>
          </div>
          <button
            onClick={onLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-rose-900/50 text-slate-200 text-xs font-medium transition-colors"
          >
            <LogOut className="w-3.5 h-3.5" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden flex items-center justify-between px-4 py-3 bg-slate-900 text-white border-b border-slate-800">
          <button onClick={() => setMobileOpen(true)}>
            <Menu className="w-6 h-6" />
          </button>
          <span className="font-bold">RETENX</span>
          <button onClick={onToggleDark}>
            {darkMode ? <Sun className="w-5 h-5 text-amber-400" /> : <Moon className="w-5 h-5" />}
          </button>
        </header>

        <main className="flex-1 p-4 md:p-6 lg:p-8 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
};
