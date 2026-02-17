import { useState, useEffect } from 'react';
import { fetchStrategy } from '../api/client';
import type { TeamStrategySummary } from '../types';

interface Props { seriesId: number; teamId?: string; }

export default function StrategyView({ seriesId, teamId }: Props) {
  const [data, setData] = useState<TeamStrategySummary | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!seriesId) return;
    fetchStrategy(seriesId, teamId).then(d => { setData(d); setLoading(false); }).catch(() => setLoading(false));
  }, [seriesId, teamId]);

  if (loading) return <div style={{ color: '#8b978f', padding: 40 }}>Loading strategy data...</div>;
  if (!data) return <div style={{ color: '#8b978f', padding: 40 }}>No strategy data available.</div>;

  const WinRateBar = ({ label, rate }: { label: string; rate: number }) => (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, marginBottom: 4 }}>
        <span>{label}</span>
        <span style={{ fontWeight: 700, color: rate > 0.5 ? '#00d4aa' : '#ff4655' }}>{(rate * 100).toFixed(1)}%</span>
      </div>
      <div style={{ background: '#1a2634', borderRadius: 4, height: 8 }}>
        <div style={{ width: `${rate * 100}%`, height: '100%', borderRadius: 4, background: rate > 0.5 ? '#00d4aa' : '#ff4655' }} />
      </div>
    </div>
  );

  return (
    <div>
      <h2 style={{ fontSize: 24, fontWeight: 700, color: '#ff4655', marginBottom: 20, textTransform: 'uppercase', letterSpacing: 2 }}>
        Strategy Analysis
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
        {/* Round Type Win Rates */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Win Rate by Economy Phase
          </h3>
          {Object.entries(data.round_type_win_rates).map(([phase, rate]) => (
            <WinRateBar key={phase} label={phase.replace('_', ' ').toUpperCase()} rate={rate} />
          ))}
        </div>

        {/* Win Type Distribution */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Win Type Distribution
          </h3>
          {Object.entries(data.win_type_distribution).map(([type, pct]) => (
            <WinRateBar key={type} label={type} rate={pct} />
          ))}
        </div>

        {/* Half-Side Performance */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Side Performance by Map
          </h3>
          {Object.entries(data.half_side_performance).map(([map, perf]) => (
            <div key={map} style={{ marginBottom: 16 }}>
              <div style={{ fontWeight: 600, marginBottom: 8 }}>{map}</div>
              <WinRateBar label="Attack" rate={(perf as any).attack_win_rate} />
              <WinRateBar label="Defense" rate={(perf as any).defense_win_rate} />
            </div>
          ))}
        </div>

        {/* Site Preferences */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Site Preferences
          </h3>
          {Object.keys(data.site_preferences).length === 0 ? (
            <div style={{ color: '#5a6672', fontSize: 13 }}>No site data available (events JSONL not loaded)</div>
          ) : (
            Object.entries(data.site_preferences).map(([site, stats]) => (
              <div key={site} style={{ marginBottom: 10 }}>
                <WinRateBar label={`Site ${(stats as any).site_name} (${(stats as any).attack_count} attacks)`} rate={(stats as any).win_rate} />
              </div>
            ))
          )}
        </div>
      </div>

      {/* Agent Compositions */}
      {data.agent_compositions.length > 0 && (
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, marginTop: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Agent Compositions
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: 12 }}>
            {data.agent_compositions.map((comp, i) => (
              <div key={i} style={{ background: '#1a2634', borderRadius: 6, padding: 12 }}>
                <div style={{ fontWeight: 600, marginBottom: 6 }}>{comp.map_name}</div>
                <div style={{ fontSize: 13, color: '#8b978f', marginBottom: 6 }}>{comp.agents.join(', ')}</div>
                <div style={{ fontSize: 13 }}>
                  Played: {comp.games_played} · Win Rate: <b style={{ color: comp.win_rate > 0.5 ? '#00d4aa' : '#ff4655' }}>{(comp.win_rate * 100).toFixed(0)}%</b>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
