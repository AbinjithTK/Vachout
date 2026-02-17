import { useState, useEffect } from 'react';
import { fetchReview } from '../api/client';
import type { GameReviewAgenda } from '../types';

interface Props { seriesId: number; }

export default function GameReview({ seriesId }: Props) {
  const [data, setData] = useState<GameReviewAgenda | null>(null);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!seriesId) return;
    fetchReview(seriesId).then(d => { setData(d); setLoading(false); }).catch(() => setLoading(false));
  }, [seriesId]);

  if (loading) return (
    <div style={{ color: '#8b978f', padding: 60, textAlign: 'center' }}>
      <div style={{ fontSize: 32, marginBottom: 12 }}>📋</div>
      <div>Generating game review agenda...</div>
      <div style={{ fontSize: 12, marginTop: 8, color: '#5a6672' }}>AI is analyzing rounds and player performance</div>
    </div>
  );
  if (!data) return <div style={{ color: '#8b978f', padding: 40 }}>No review data available.</div>;

  const toggle = (key: string) => setExpanded(prev => ({ ...prev, [key]: !prev[key] }));

  return (
    <div style={{ display: 'flex', gap: 24 }}>
      {/* Main content */}
      <div style={{ flex: 1 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700, color: '#ff4655', marginBottom: 6, textTransform: 'uppercase', letterSpacing: 2 }}>
          Game Review Agenda
        </h2>

        {/* Match Narrative */}
        {data.match_narrative && (
          <p style={{ color: '#8b978f', fontSize: 14, marginBottom: 20, lineHeight: 1.6, fontStyle: 'italic', borderLeft: '3px solid #ecb22e', paddingLeft: 16 }}>
            {data.match_narrative}
          </p>
        )}

        {/* Impactful Rounds */}
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, marginBottom: 20 }}>
          <h3 style={{ fontSize: 14, fontWeight: 600, marginBottom: 12, color: '#8b978f', textTransform: 'uppercase' }}>
            Key Rounds to Review
          </h3>
          <div style={{ display: 'flex', gap: 10 }}>
            {data.impactful_rounds.map(r => (
              <div key={r} style={{
                background: '#ff465533', border: '2px solid #ff4655', borderRadius: 8,
                width: 50, height: 50, display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontSize: 20, fontWeight: 700, color: '#ff4655',
              }}>
                {r}
              </div>
            ))}
          </div>
        </div>

        {/* Sections */}
        {Object.entries(data.sections).map(([section, items]) => (
          <div key={section} style={{ background: '#1f2d3d', borderRadius: 8, marginBottom: 12, overflow: 'hidden' }}>
            <div onClick={() => toggle(section)} style={{
              padding: '16px 20px', cursor: 'pointer', display: 'flex', justifyContent: 'space-between',
              alignItems: 'center', borderBottom: expanded[section] ? '1px solid #253545' : 'none',
            }}>
              <h3 style={{ fontSize: 16, fontWeight: 600, textTransform: 'uppercase' }}>
                {section.replace(/_/g, ' ')}
              </h3>
              <span style={{ color: '#8b978f', fontSize: 13 }}>
                {items.length} items {expanded[section] ? '▲' : '▼'}
              </span>
            </div>
            {expanded[section] && (
              <div style={{ padding: 20 }}>
                {items.map((item, i) => (
                  <div key={i} style={{ background: '#1a2634', borderRadius: 6, marginBottom: 10, overflow: 'hidden', borderLeft: '3px solid #ff4655' }}>
                    <div style={{ padding: 16 }}>
                      <div style={{ fontWeight: 600, fontSize: 15, marginBottom: 4 }}>{item.title}</div>
                      <div style={{ color: '#ecb22e', fontSize: 12, marginBottom: 8 }}>{item.round_reference}</div>
                      <div style={{ fontSize: 14, color: '#ece8e1', marginBottom: 8 }}>{item.description}</div>
                      {item.data_points.length > 0 && (
                        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                          {item.data_points.map((dp, j) => (
                            <span key={j} style={{ background: '#253545', padding: '4px 10px', borderRadius: 4, fontSize: 12, color: '#8b978f' }}>
                              {dp}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    {item.coaching_action && (
                      <div style={{ background: '#152030', padding: '10px 16px', borderTop: '1px solid #253545', display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span style={{ fontSize: 13 }}>📋</span>
                        <span style={{ fontSize: 12, color: '#ecb22e', fontWeight: 600 }}>ACTION:</span>
                        <span style={{ fontSize: 12, color: '#ece8e1' }}>{item.coaching_action}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>

      {/* Practice Priorities Sidebar */}
      <div style={{ width: 260, flexShrink: 0 }}>
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, position: 'sticky', top: 24 }}>
          <h3 style={{ fontSize: 14, fontWeight: 700, color: '#ecb22e', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
            <span>🎯</span> Practice Priorities
          </h3>
          <p style={{ fontSize: 11, color: '#5a6672', marginBottom: 16 }}>Before next match</p>

          {(data.practice_priorities && data.practice_priorities.length > 0) ? (
            data.practice_priorities.map((item, i) => (
              <div key={i} style={{
                display: 'flex', alignItems: 'flex-start', gap: 10, padding: '10px 0',
                borderBottom: i < (data.practice_priorities?.length || 0) - 1 ? '1px solid #253545' : 'none',
              }}>
                <div style={{
                  width: 24, height: 24, borderRadius: '50%', flexShrink: 0,
                  background: i === 0 ? '#ff465533' : i === 1 ? '#ecb22e33' : '#00d4aa33',
                  border: `2px solid ${i === 0 ? '#ff4655' : i === 1 ? '#ecb22e' : '#00d4aa'}`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  fontSize: 12, fontWeight: 700, color: i === 0 ? '#ff4655' : i === 1 ? '#ecb22e' : '#00d4aa',
                }}>
                  {i + 1}
                </div>
                <div style={{ fontSize: 13, color: '#ece8e1', lineHeight: 1.4 }}>{item}</div>
              </div>
            ))
          ) : (
            <div style={{ fontSize: 12, color: '#5a6672' }}>Review the agenda items for practice focus areas</div>
          )}
        </div>
      </div>
    </div>
  );
}
