import { useState, useEffect } from 'react';
import { fetchEconomy } from '../api/client';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import type { EconomyAnalysis } from '../types';

interface Props { seriesId: number; teamId?: string; }

export default function EconomyView({ seriesId, teamId }: Props) {
  const [data, setData] = useState<EconomyAnalysis | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!seriesId) return;
    fetchEconomy(seriesId, teamId).then(d => { setData(d); setLoading(false); }).catch(() => setLoading(false));
  }, [seriesId, teamId]);

  if (loading) return <div style={{ color: '#8b978f', padding: 40 }}>Loading economy data...</div>;
  if (!data) return <div style={{ color: '#8b978f', padding: 40 }}>No economy data available.</div>;

  return (
    <div>
      <h2 style={{ fontSize: 24, fontWeight: 700, color: '#ff4655', marginBottom: 20, textTransform: 'uppercase', letterSpacing: 2 }}>
        Economy Analysis
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginBottom: 20 }}>
        {/* Phase Win Rates */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Win Rate by Economy Phase
          </h3>
          {Object.entries(data.phase_win_rates).map(([phase, rate]) => (
            <div key={phase} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid #253545' }}>
              <span style={{ textTransform: 'uppercase', fontSize: 13 }}>{phase.replace('_', ' ')}</span>
              <span style={{ fontWeight: 700, color: rate > 0.5 ? '#00d4aa' : '#ff4655' }}>{(rate * 100).toFixed(1)}%</span>
            </div>
          ))}
        </div>

        {/* Pistol Impact */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Pistol Round Impact
          </h3>
          <div style={{ display: 'grid', gap: 12 }}>
            <div style={{ background: '#1a2634', borderRadius: 6, padding: 12, textAlign: 'center' }}>
              <div style={{ fontSize: 12, color: '#8b978f' }}>PISTOL WIN RATE</div>
              <div style={{ fontSize: 28, fontWeight: 700, color: '#ecb22e' }}>{(data.pistol_impact.pistol_win_rate * 100).toFixed(0)}%</div>
            </div>
            <div style={{ display: 'flex', gap: 12 }}>
              <div style={{ flex: 1, background: '#1a2634', borderRadius: 6, padding: 12, textAlign: 'center' }}>
                <div style={{ fontSize: 11, color: '#8b978f' }}>AFTER PISTOL WIN</div>
                <div style={{ fontSize: 22, fontWeight: 700, color: '#00d4aa' }}>{(data.pistol_impact.win_rate_after_pistol_win * 100).toFixed(0)}%</div>
              </div>
              <div style={{ flex: 1, background: '#1a2634', borderRadius: 6, padding: 12, textAlign: 'center' }}>
                <div style={{ fontSize: 11, color: '#8b978f' }}>AFTER PISTOL LOSS</div>
                <div style={{ fontSize: 22, fontWeight: 700, color: '#ff4655' }}>{(data.pistol_impact.win_rate_after_pistol_loss * 100).toFixed(0)}%</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Money Trend Chart */}
      {data.money_trend.length > 0 && (
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Economy Trend
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={data.money_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#253545" />
              <XAxis dataKey="round" stroke="#5a6672" fontSize={12} />
              <YAxis stroke="#5a6672" fontSize={12} />
              <Tooltip contentStyle={{ background: '#1a2634', border: '1px solid #253545', borderRadius: 6, color: '#ece8e1' }} />
              <Line type="monotone" dataKey="team_loadout" stroke="#ff4655" name="Loadout" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="team_money" stroke="#ecb22e" name="Money" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="team_net_worth" stroke="#00d4aa" name="Net Worth" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Buy Deviations */}
      {data.buy_deviations.length > 0 && (
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Buy Deviations ({data.buy_deviations.length})
          </h3>
          <div style={{ maxHeight: 200, overflowY: 'auto' }}>
            {data.buy_deviations.slice(0, 15).map((d, i) => (
              <div key={i} style={{ background: '#1a2634', padding: 10, borderRadius: 4, marginBottom: 6, fontSize: 13, borderLeft: '3px solid #ecb22e' }}>
                <span style={{ color: '#ecb22e', fontWeight: 600 }}>R{d.round}</span> · {d.player}: ${d.player_loadout} (team avg: ${d.team_avg})
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
