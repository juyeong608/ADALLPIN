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
import { CostOptimization } from './pages/CostOptimization';
import { Report } from './pages/Report';
import { PerformanceAnalysis } from './pages/PerformanceAnalysis';
import { Debug } from './Debug';
import ErrorBoundary from './components/common/ErrorBoundary';

function App() {
  console.log('App component rendered');
  
  return (
    <Provider store={store}>
      <ErrorBoundary>
        <Router>
          <Routes>
            <Route path="/debug" element={<Debug />} />
            <Route path="/" element={<GlobalLayout />}>
              <Route index element={<Navigate to="/dashboard" />} />
              <Route path="dashboard" element={<CampaignHome />} />
              <Route path="analysis" element={<ChannelAnalysis />} />
              <Route path="creatives" element={<CreativeAnalysis />} />
              <Route path="hitl" element={<HitlCenter />} />
              <Route path="portfolio" element={<PortfolioView />} />
              <Route path="agent" element={<AgentChat />} />
              <Route path="cost" element={<CostOptimization />} />
              <Route path="report" element={<Report />} />
              <Route path="performance" element={<PerformanceAnalysis />} />
            </Route>
          </Routes>
        </Router>
      </ErrorBoundary>
    </Provider>
  );
}

export default App;
