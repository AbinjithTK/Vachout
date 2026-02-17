import { Routes, Route, Link, useLocation } from 'react-router-dom';
import { useState } from 'react';
import MatchSelector from './components/MatchSelector';
import MatchOverview from './components/MatchOverview';
import PlayerProfiles from './components/PlayerProfiles';
import StrategyView from './components/StrategyView';
import EconomyView from './components/EconomyView';
import GameReview from './components/GameReview';
import InsightsView from './components/InsightsView';
import ScenarioView from './components/ScenarioView';
import CoachChat from './components/CoachChat';
import type { MatchData } from './types';

function App() {
  const [matchData, setMatchData] = useState<MatchData | null>(null);
  const [seriesId, setSeriesId] = useState<number | null>(null);
  const [teamId, setTeamId] = useState<string | undefined>();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const location = useLocation();

  const navItems = [
    { path: `/series/${seriesId}`, label: 'Overview', icon: '📊' },
    { path: `/series/${seriesId}/players`, label: 'Players', icon: '👤' },
    { path: `/series/${seriesId}/strategy`, label: 'Strategy', icon: '🎯' },
    { path: `/series/${seriesId}/economy`, label: 'Economy', icon: '💰' },
    { path: `/series/${seriesId}/review`, label: 'Review', icon: '📋' },
    { path: `/series/${seriesId}/insights`, label: 'Insights', icon: '🧠' },
    { path: `/series/${seriesId}/chat`, label: 'AI Coach', icon: '💬' },
    { path: `/series/${seriesId}/scenario`, label: 'What-If', icon: '🔮' },
  ];

  const sidebarW = sidebarOpen ? 200 : 60;

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: '#0e1923', color: '#ece8e1' }}>
      {/* Sidebar */}
      <nav
        onMouseEnter={() => setSidebarOpen(true)}
        onMouseLeave={() => setSidebarOpen(false)}
        style={{
          width: sidebarW, background: '#1a2634', padding: '20px 0',
          borderRight: '1px solid #253545', position: 'fixed', height: '100vh',
          display: 'flex', flexDirection: 'column', transition: 'width 0.2s ease',
          zIndex: 100, overflow: 'hidden',
        }}
      >
        <Link to="/" style={{ padding: '0 14px', marginBottom: 28, display: 'flex', alignItems: 'center', gap: 8, textDecoration: 'none' }}>
          <div style={{
            width: 32, height: 32, borderRadius: 6, background: '#ff4655',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 16, fontWeight: 900, color: '#fff', flexShrink: 0,
          }}>V</div>
          {sidebarOpen && (
            <span style={{ fontSize: 18, fontWeight: 800, color: '#ff4655', letterSpacing: 3, whiteSpace: 'nowrap' }}>ACHOUT</span>
          )}
        </Link>

        {seriesId && navItems.map(item => {
          const active = location.pathname === item.path;
          return (
            <Link key={item.path} to={item.path} style={{
              display: 'flex', alignItems: 'center', gap: 12,
              padding: '10px 14px', color: active ? '#ff4655' : '#8b978f',
              background: active ? '#ff465512' : 'transparent',
              borderLeft: active ? '3px solid #ff4655' : '3px solid transparent',
              fontSize: 13, fontWeight: 600, transition: 'all 0.15s', whiteSpace: 'nowrap',
              textDecoration: 'none',
            }}>
              <span style={{ fontSize: 17, width: 28, textAlign: 'center', flexShrink: 0 }}>{item.icon}</span>
              {sidebarOpen && <span>{item.label}</span>}
            </Link>
          );
        })}

        <div style={{ marginTop: 'auto', padding: '12px 14px', fontSize: 9, color: '#5a6672', whiteSpace: 'nowrap' }}>
          {sidebarOpen && (
            <div>
              <div style={{ marginBottom: 4 }}>GRID Data · Gemini AI</div>
              <div>Strands Agent Pattern</div>
            </div>
          )}
        </div>
      </nav>

      {/* Main */}
      <main style={{ marginLeft: sidebarW, flex: 1, padding: '24px 32px', transition: 'margin-left 0.2s ease', maxWidth: 1200 }}>
        <Routes>
          <Route path="/" element={
            <MatchSelector onSelect={(sid, data, tid) => { setSeriesId(sid); setMatchData(data); setTeamId(tid); }} />
          } />
          <Route path="/series/:id" element={<MatchOverview matchData={matchData} />} />
          <Route path="/series/:id/players" element={<PlayerProfiles seriesId={seriesId!} teamId={teamId} />} />
          <Route path="/series/:id/strategy" element={<StrategyView seriesId={seriesId!} teamId={teamId} />} />
          <Route path="/series/:id/economy" element={<EconomyView seriesId={seriesId!} teamId={teamId} />} />
          <Route path="/series/:id/review" element={<GameReview seriesId={seriesId!} />} />
          <Route path="/series/:id/insights" element={<InsightsView seriesId={seriesId!} />} />
          <Route path="/series/:id/chat" element={<CoachChat seriesId={seriesId!} />} />
          <Route path="/series/:id/scenario" element={<ScenarioView seriesId={seriesId!} matchData={matchData} />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
