import { useState, useEffect } from 'react';
import { fetchPlayers } from '../api/client';
import type { PlayerProfile } from '../types';
import { theme } from '../styles/theme';

interface Props { seriesId: number; teamId?: string; }

export default function PlayerProfiles({ seriesId, teamId }: Props) {
  const [players, setPlayers] = useState<PlayerProfile[]>([]);
  const [selected, setSelected] = useState<PlayerProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!seriesId) return;
    setLoading(true);
    fetchPlayers(seriesId, teamId).then(p => { setPlayers(p); setLoading(false); }).catch(() => setLoading(false));
  }, [seriesId, teamId]);

  if (loading) return <div style={{ color: '#8b978f', padding: 40 }}>Loading player data...</div>;

  const StatBox = ({ label, value, color }: { label: string; value: string | number; color?: string }) => (
    <div style={{ background: '#1a2634', borderRadius: 6, padding: '10px 14px', textAlign: 'center' }}>
      <div style={{ fontSize: 12, color: '#8b978f', textTransform: 'uppercase', letterSpacing: 1 }}>{label}</div>
      <div style={{ fontSize: 22, fontWeight: 700, color: color || '#ece8e1', marginTop: 4 }}>{value}</div>
    </div>
  );

  return (
    <div>
      <h2 style={{ fontSize: 24, fontWeight: 700, color: '#ff4655', marginBottom: 20, textTransform: 'uppercase', letterSpacing: 2 }}>
        Player Profiles
      </h2>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: 12, marginBottom: 30 }}>
        {players.map(p => (
          <div key={p.player_id} onClick={() => setSelected(p)} style={{
            background: selected?.player_id === p.player_id ? '#253545' : '#1f2d3d',
            border: selected?.player_id === p.player_id ? '2px solid #ff4655' : '2px solid transparent',
            borderRadius: 8, padding: 16, cursor: 'pointer', transition: 'all 0.2s',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 700, fontSize: 16 }}>{p.player_name}</span>
              <span style={{
                fontSize: 11, padding: '2px 8px', borderRadius: 4, fontWeight: 600,
                background: (theme.role as Record<string, string>)[p.agent_role] + '33',
                color: (theme.role as Record<string, string>)[p.agent_role] || '#8b978f',
              }}>{p.agent_role?.toUpperCase()}</span>
            </div>
            <div style={{ color: '#8b978f', fontSize: 13, marginTop: 4 }}>{p.agent_name}</div>
            <div style={{ display: 'flex', gap: 12, marginTop: 10, fontSize: 13 }}>
              <span>KAST: <b style={{ color: '#00d4aa' }}>{(p.kast * 100).toFixed(0)}%</b></span>
              <span>KD: <b>{p.kd_ratio}</b></span>
              <span>HS: <b>{(p.headshot_pct * 100).toFixed(0)}%</b></span>
            </div>
          </div>
        ))}
      </div>

      {selected && (
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
            <div>
              <h3 style={{ fontSize: 22, fontWeight: 700 }}>{selected.player_name}</h3>
              <span style={{ color: '#8b978f' }}>{selected.agent_name} · {selected.agent_role}</span>
            </div>
            {selected.is_outlier?.free_death && (
              <span style={{ background: '#ff465533', color: '#ff4655', padding: '4px 12px', borderRadius: 4, fontSize: 12, fontWeight: 600 }}>
                ⚠ FREE DEATH OUTLIER
              </span>
            )}
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(120px, 1fr))', gap: 10, marginBottom: 20 }}>
            <StatBox label="KAST" value={`${(selected.kast * 100).toFixed(1)}%`} color="#00d4aa" />
            <StatBox label="K/D" value={selected.kd_ratio} />
            <StatBox label="HS%" value={`${(selected.headshot_pct * 100).toFixed(1)}%`} />
            <StatBox label="FK Rate" value={`${(selected.first_kill_rate * 100).toFixed(1)}%`} />
            <StatBox label="FD Rate" value={`${(selected.first_death_rate * 100).toFixed(1)}%`} color={selected.first_death_rate > 0.15 ? '#ff4655' : undefined} />
            <StatBox label="Clutch" value={`${(selected.clutch_success_rate * 100).toFixed(0)}%`} />
            <StatBox label="OP Dep" value={`${(selected.operator_dependency * 100).toFixed(0)}%`} />
            <StatBox label="FD Impact" value={`${(selected.free_death_round_loss_correlation * 100).toFixed(0)}%`} color="#ff4655" />
          </div>

          {/* Weapon Profile */}
          {Object.keys(selected.weapon_profile).length > 0 && (
            <div style={{ marginBottom: 20 }}>
              <h4 style={{ fontSize: 14, color: '#8b978f', marginBottom: 10, textTransform: 'uppercase' }}>Weapon Kills</h4>
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                {Object.entries(selected.weapon_profile).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([weapon, kills]) => (
                  <span key={weapon} style={{ background: '#1a2634', padding: '6px 12px', borderRadius: 4, fontSize: 13 }}>
                    {weapon}: <b>{kills}</b>
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Multikills */}
          <div style={{ marginBottom: 20 }}>
            <h4 style={{ fontSize: 14, color: '#8b978f', marginBottom: 10, textTransform: 'uppercase' }}>Multikills</h4>
            <div style={{ display: 'flex', gap: 12 }}>
              {Object.entries(selected.multikills).map(([type, count]) => (
                <span key={type} style={{ background: '#1a2634', padding: '6px 12px', borderRadius: 4, fontSize: 13 }}>
                  {type}: <b style={{ color: count > 0 ? '#ecb22e' : '#5a6672' }}>{count}</b>
                </span>
              ))}
            </div>
          </div>

          {/* Mistakes */}
          {selected.mistakes.length > 0 && (
            <div>
              <h4 style={{ fontSize: 14, color: '#8b978f', marginBottom: 10, textTransform: 'uppercase' }}>
                Detected Mistakes ({selected.mistakes.length})
              </h4>
              <div style={{ maxHeight: 200, overflowY: 'auto' }}>
                {selected.mistakes.slice(0, 10).map((m, i) => (
                  <div key={i} style={{ background: '#1a2634', padding: 10, borderRadius: 4, marginBottom: 6, fontSize: 13, borderLeft: '3px solid #ff4655' }}>
                    <span style={{ color: '#ff4655', fontWeight: 600 }}>R{m.round_number}</span> · {m.context}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Coaching Notes */}
          <div style={{ marginTop: 20, background: '#152030', borderRadius: 8, padding: 16, borderLeft: '4px solid #ecb22e' }}>
            <h4 style={{ fontSize: 13, color: '#ecb22e', fontWeight: 700, textTransform: 'uppercase', letterSpacing: 1, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <span>📋</span> Coaching Notes
            </h4>
            <div style={{ fontSize: 13, color: '#ece8e1', lineHeight: 1.6 }}>
              {getCoachingNotes(selected)}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function getCoachingNotes(p: PlayerProfile): string {
  const notes: string[] = [];
  if (p.free_death_round_loss_correlation > 0.8) {
    notes.push(`Critical: Team loses ${(p.free_death_round_loss_correlation * 100).toFixed(0)}% of rounds after ${p.player_name}'s free deaths. Priority 1 fix.`);
  } else if (p.free_death_round_loss_correlation > 0.6) {
    notes.push(`${p.player_name}'s positioning needs work — ${(p.free_death_round_loss_correlation * 100).toFixed(0)}% round loss on free deaths.`);
  }
  if (p.first_death_rate > 0.2) {
    notes.push(`High first-death rate (${(p.first_death_rate * 100).toFixed(0)}%). Review entry timing and flash support.`);
  }
  if (p.first_kill_rate > 0.2) {
    notes.push(`Strong entry fragger (${(p.first_kill_rate * 100).toFixed(0)}% FK rate). Give them space to make plays.`);
  }
  if (p.operator_dependency > 0.3) {
    notes.push(`Heavy Operator reliance (${(p.operator_dependency * 100).toFixed(0)}%). Run rifle-only scrims to build versatility.`);
  }
  if (p.clutch_success_rate > 0.3) {
    notes.push(`Clutch performer (${(p.clutch_success_rate * 100).toFixed(0)}% success). Trust them in late-round situations.`);
  }
  if (p.kast < 0.6) {
    notes.push(`Low KAST (${(p.kast * 100).toFixed(0)}%). Focus on trading drills and staying alive for info.`);
  }
  if (notes.length === 0) {
    notes.push(`Solid performance. K/D ${p.kd_ratio}, KAST ${(p.kast * 100).toFixed(0)}%. Maintain current form.`);
  }
  return notes.join(' ');
}
