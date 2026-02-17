import { useState } from 'react';
import { postScenario } from '../api/client';
import type { MatchData, ScenarioResult } from '../types';

interface Props { seriesId: number; matchData: MatchData | null; }

export default function ScenarioView({ seriesId, matchData }: Props) {
  const [form, setForm] = useState({
    round_number: 1, player_count_team: 5, player_count_opponent: 5,
    economy_phase: 'full_buy', side: 'attack', alternative_action: 'retake',
  });
  const [result, setResult] = useState<ScenarioResult | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const r = await postScenario(seriesId, form);
      setResult(r);
    } catch { setResult(null); }
    setLoading(false);
  };

  const CONFIDENCE_COLORS: Record<string, string> = { high: '#00d4aa', medium: '#ecb22e', low: '#ff4655' };

  return (
    <div>
      <h2 style={{ fontSize: 24, fontWeight: 700, color: '#ff4655', marginBottom: 8, textTransform: 'uppercase', letterSpacing: 2 }}>
        What-If Scenarios
      </h2>
      <p style={{ color: '#5a6672', fontSize: 13, marginBottom: 20 }}>
        Simulate round outcomes based on historical data patterns
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
        {/* Input Form */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Scenario Parameters
          </h3>
          {[
            { label: 'Round Number', key: 'round_number', type: 'number' },
            { label: 'Your Players Alive', key: 'player_count_team', type: 'number' },
            { label: 'Opponent Players Alive', key: 'player_count_opponent', type: 'number' },
          ].map(field => (
            <div key={field.key} style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', fontSize: 12, color: '#8b978f', marginBottom: 4, textTransform: 'uppercase' }}>{field.label}</label>
              <input type={field.type} value={(form as any)[field.key]}
                onChange={e => setForm({ ...form, [field.key]: field.type === 'number' ? parseInt(e.target.value) || 0 : e.target.value })}
                style={{ width: '100%', background: '#1a2634', border: '1px solid #253545', borderRadius: 4, padding: 8, color: '#ece8e1', fontSize: 14 }}
              />
            </div>
          ))}
          {[
            { label: 'Economy Phase', key: 'economy_phase', options: ['pistol', 'eco', 'half_buy', 'force_buy', 'full_buy'] },
            { label: 'Side', key: 'side', options: ['attack', 'defense'] },
            { label: 'Alternative Action', key: 'alternative_action', options: ['save', 'retake', 'push', 'hold', 'rotate'] },
          ].map(field => (
            <div key={field.key} style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', fontSize: 12, color: '#8b978f', marginBottom: 4, textTransform: 'uppercase' }}>{field.label}</label>
              <select value={(form as any)[field.key]}
                onChange={e => setForm({ ...form, [field.key]: e.target.value })}
                style={{ width: '100%', background: '#1a2634', border: '1px solid #253545', borderRadius: 4, padding: 8, color: '#ece8e1', fontSize: 14 }}
              >
                {field.options.map(o => <option key={o} value={o}>{o.replace('_', ' ').toUpperCase()}</option>)}
              </select>
            </div>
          ))}
          <button onClick={handleSubmit} disabled={loading} style={{
            width: '100%', background: '#ff4655', color: '#fff', border: 'none', borderRadius: 6,
            padding: '12px', cursor: 'pointer', fontWeight: 700, fontSize: 15, marginTop: 8,
            opacity: loading ? 0.5 : 1,
          }}>
            {loading ? 'Computing...' : 'Run Scenario'}
          </button>
        </div>

        {/* Result */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20 }}>
          <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#8b978f', textTransform: 'uppercase' }}>
            Result
          </h3>
          {result ? (
            <div>
              <div style={{ textAlign: 'center', marginBottom: 20 }}>
                <div style={{ fontSize: 14, color: '#8b978f', marginBottom: 8 }}>ESTIMATED WIN PROBABILITY</div>
                <div style={{ fontSize: 56, fontWeight: 700, color: result.estimated_win_probability > 0.5 ? '#00d4aa' : '#ff4655' }}>
                  {(result.estimated_win_probability * 100).toFixed(1)}%
                </div>
                <div style={{
                  display: 'inline-block', padding: '4px 12px', borderRadius: 4, marginTop: 8,
                  background: (CONFIDENCE_COLORS[result.confidence] || '#8b978f') + '33',
                  color: CONFIDENCE_COLORS[result.confidence] || '#8b978f',
                  fontSize: 13, fontWeight: 600,
                }}>
                  {result.confidence.toUpperCase()} CONFIDENCE
                </div>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <div style={{ background: '#1a2634', borderRadius: 6, padding: 12, textAlign: 'center' }}>
                  <div style={{ fontSize: 11, color: '#8b978f' }}>SAMPLE SIZE</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{result.sample_size}</div>
                </div>
                <div style={{ background: '#1a2634', borderRadius: 6, padding: 12, textAlign: 'center' }}>
                  <div style={{ fontSize: 11, color: '#8b978f' }}>ACTUAL OUTCOME</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{result.actual_outcome}</div>
                </div>
              </div>
            </div>
          ) : (
            <div style={{ color: '#5a6672', textAlign: 'center', padding: 40 }}>
              Configure a scenario and click "Run Scenario" to see results
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
