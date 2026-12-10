import React, { useState } from 'react';
import { clearToken, getToken } from './api/client';
import { Layout, PageId } from './components/Layout';
import { AIAssistant } from './pages/AIAssistant';
import { CampaignAnalytics } from './pages/CampaignAnalytics';
import { ChurnPrediction } from './pages/ChurnPrediction';
import { CustomerIntelligence } from './pages/CustomerIntelligence';
import { ExecutiveDashboard } from './pages/ExecutiveDashboard';
import { ExplainableAI } from './pages/ExplainableAI';
import { LandingPage } from './pages/LandingPage';
import { ReportsAndUpload } from './pages/ReportsAndUpload';
import { RevenueAnalytics } from './pages/RevenueAnalytics';
import { StrategySimulator } from './pages/StrategySimulator';

export function App() {
  const [user, setUser] = useState<any>(() => {
    const token = getToken();
    const saved = localStorage.getItem('retenx_user');
    return token && saved ? JSON.parse(saved) : null;
  });
  const [activePage, setActivePage] = useState<PageId>('overview');
  const [darkMode, setDarkMode] = useState(false);

  if (!user) {
    return <LandingPage onAuthSuccess={(u) => setUser(u)} />;
  }

  const handleLogout = () => {
    clearToken();
    setUser(null);
  };

  return (
    <Layout
      activePage={activePage}
      onNavigate={setActivePage}
      user={user}
      onLogout={handleLogout}
      darkMode={darkMode}
      onToggleDark={() => setDarkMode((d) => !d)}
    >
      {activePage === 'overview' && <ExecutiveDashboard />}
      {activePage === 'customers' && <CustomerIntelligence />}
      {activePage === 'churn' && <ChurnPrediction />}
      {activePage === 'xai' && <ExplainableAI />}
      {activePage === 'revenue' && <RevenueAnalytics />}
      {activePage === 'simulator' && <StrategySimulator />}
      {activePage === 'campaigns' && <CampaignAnalytics />}
      {activePage === 'ai' && <AIAssistant />}
      {activePage === 'reports' && <ReportsAndUpload />}
    </Layout>
  );
}

export default App;
