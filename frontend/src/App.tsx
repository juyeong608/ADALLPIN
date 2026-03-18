import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { store } from './app/store';
import { GlobalLayout } from './components/layout/GlobalLayout';
import { CampaignHome } from './pages/CampaignHome';
import { ChannelAnalysis } from './pages/ChannelAnalysis';
import { CreativeAnalysis } from './pages/CreativeAnalysis';
import { HitlCenter } from './pages/HitlCenter';
import { PortfolioView } from './pages/PortfolioView';
import { AgentChat } from './pages/AgentChat';

function App() {
  return (
    <Provider store={store}>
      <Router>
        <Routes>
          <Route path="/" element={<GlobalLayout />}>
            <Route index element={<Navigate to="/dashboard" />} />
            <Route path="dashboard" element={<CampaignHome />} />
            <Route path="analysis" element={<ChannelAnalysis />} />
            <Route path="creatives" element={<CreativeAnalysis />} />
            <Route path="hitl" element={<HitlCenter />} />
            <Route path="portfolio" element={<PortfolioView />} />
            <Route path="agent" element={<AgentChat />} />
          </Route>
        </Routes>
      </Router>
    </Provider>
  );
}

export default App;