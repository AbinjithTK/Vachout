import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchTournaments, fetchTournamentSeries, ingestSeries } from '../api/client';
import type { Tournament, SeriesSummary, MatchData } from '../types';

interface Props {
  onSelect: (seriesId: number, data: MatchData, teamId?: string) => void;
}

export default function MatchSelector({ onSelect }: Props) {
  const [tournaments, setTournaments] = useState<Tournament[]>([]);
  const [series, setSeries] = useState<SeriesSummary[]>([]);
  const [selectedTournament, setSelectedTournament] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [ingesting, setIngesting] = useState<number | null>(null);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    fetchTournaments().then(setTournaments).catch(e => setError(e.message));
  }, []);

  const handleTournamentSelect = async (tid: number) => {
    setSelectedTournament(tid);
    setLoading(true);
    try {
      const s = await fetchTournamentSeries(tid);
      setSeries(s);
    } catch (e: any) { setError(e.message); }
    setLoading(false);
  };

  const handleSeriesSelect = async (sid: number, teamId?: string) => {
    setIngesting(sid);
    try {
      const result = await ingestSeries(sid);
      onSelect(sid, result.data, teamId);
      navigate(`/series/${sid}`);
    } catch (e: any) { setError(e.message); }
    setIngesting(null);
  };

  return (
    <div>
      <div style={{ textAlign: 'center', marginBottom: 40 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 12, marginBottom: 12 }}>
          <div style={{
            width: 48, height: 48, borderRadius: 10, background: '#ff4655',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 24, fontWeight: 900, color: '#fff',
          }}>V</div>
          <h1 style={{ fontSize: 40, fontWeight: 800, color: '#ff4655', letterSpacing: 4, textTransform: 'uppercase', margin: 0 }}>
            ACHOUT
          </h1>
        </div>
        <p style={{ color: '#8b978f', fontSize: 16, marginTop: 8 }}>
          AI-powered coaching analytics for competitive Valorant
        </p>
        <div style={{ display: 'flex', justifyContent: 'center', gap: 16, marginTop: 16 }}>
          {[
            { icon: '🎯', label: 'GRID Data', desc: 'Official esports data' },
            { icon: '🤖', label: 'Gemini AI', desc: 'Deep analysis' },
            { icon: '🧠', label: 'Strands Agent', desc: 'Tool-calling AI coach' },
          ].map((badge, i) => (
            <div key={i} style={{
              background: '#1f2d3d', borderRadius: 8, padding: '10px 16px',
              border: '1px solid #253545', textAlign: 'center',
            }}>
              <div style={{ fontSize: 20 }}>{badge.icon}</div>
              <div style={{ fontSize: 11, fontWeight: 700, color: '#ece8e1', marginTop: 4 }}>{badge.label}</div>
              <div style={{ fontSize: 10, color: '#5a6672' }}>{badge.desc}</div>
            </div>
          ))}
        </div>
      </div>

      {error && <div style={{ background: '#3d1f1f', border: '1px solid #ff4655', padding: 12, borderRadius: 6, marginBottom: 20, color: '#ff8888' }}>{error}</div>}

      <div style={{ marginBottom: 30 }}>
        <label style={{ display: 'block', marginBottom: 8, color: '#8b978f', fontSize: 14, textTransform: 'uppercase', letterSpacing: 1 }}>
          Select Tournament
        </label>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 12 }}>
          {tournaments.map(t => (
            <button key={t.id} onClick={() => handleTournamentSelect(t.id)} style={{
              background: selectedTournament === t.id ? '#253545' : '#1f2d3d',
              border: selectedTournament === t.id ? '2px solid #ff4655' : '2px solid transparent',
              borderRadius: 8, padding: 16, cursor: 'pointer', textAlign: 'left', color: '#ece8e1',
              transition: 'all 0.2s',
            }}>
              <div style={{ fontWeight: 600, fontSize: 15 }}>{t.name}</div>
              <div style={{ color: '#8b978f', fontSize: 13, marginTop: 4 }}>{t.start_date?.split('T')[0]}</div>
            </button>
          ))}
        </div>
      </div>

      {loading && <div style={{ textAlign: 'center', color: '#8b978f', padding: 40 }}>Loading series...</div>}

      {series.length > 0 && (
        <div>
          <label style={{ display: 'block', marginBottom: 8, color: '#8b978f', fontSize: 14, textTransform: 'uppercase', letterSpacing: 1 }}>
            Select Series
          </label>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {series.map(s => (
              <div key={s.id} style={{
                background: '#1f2d3d', borderRadius: 8, padding: 16,
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
              }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 20 }}>
                  {s.teams.map((t, i) => (
                    <span key={t.id}>
                      <span style={{ fontWeight: 600, fontSize: 16, color: t.won ? '#00d4aa' : '#ece8e1' }}>{t.name}</span>
                      <span style={{ color: '#8b978f', marginLeft: 6 }}>{t.score}</span>
                      {i === 0 && <span style={{ margin: '0 10px', color: '#5a6672' }}>vs</span>}
                    </span>
                  ))}
                  <span style={{ color: '#5a6672', fontSize: 13 }}>{s.start_time?.split('T')[0]}</span>
                </div>
                <div style={{ display: 'flex', gap: 8 }}>
                  {s.teams.map(t => (
                    <button key={t.id} onClick={() => handleSeriesSelect(s.id, t.id)}
                      disabled={ingesting === s.id}
                      style={{
                        background: '#ff4655', color: '#fff', border: 'none', borderRadius: 4,
                        padding: '8px 14px', cursor: 'pointer', fontWeight: 600, fontSize: 13,
                        opacity: ingesting === s.id ? 0.5 : 1,
                      }}>
                      {ingesting === s.id ? '...' : `Analyze ${t.name}`}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
