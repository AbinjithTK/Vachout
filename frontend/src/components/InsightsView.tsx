import { useState, useEffect } from 'react';
import { fetchInsights } from '../api/client';
import type { Insight } from '../types';

interface Props { seriesId: number; }

const CATEGORY_LABELS: Record<string, { label: string; icon: string }> = {
  player_improvement: { label: 'Player Improvement', icon: '👤' },
  strategy_adjustment: { label: 'Strategy Adjustment', icon: '🎯' },
  priority_focus: { label: 'Practice Priorities', icon: '⚡' },
};

const PRIORITY_COLORS: Record<string, string> = { high: '#ff4655', medium: '#ecb22e', low: '#00d4aa' };

export default function InsightsView({ seriesId }: Props) {
  const [insights, setInsights] = useState<Insight[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<string>('all');

  useEffect(() => {
    if (!seriesId) return;
    fetchInsights(seriesId).then(d => { setInsights(d); setLoading(false); }).catch(() => setLoading(false));
  }, [seriesId]);

  if (loading) return (
    <div style={{ color: '#8b978f', padding: 60, textAlign: 'center' }}>
      <div style={{ fontSize: 32, marginBottom: 12 }}>🧠</div>
      <div>Generating AI coaching insights...</div>
      <div style={{ fontSize: 12, marginTop: 8, color: '#5a6672' }}>Analyzing player patterns and strategy data</div>
    </div>
  );

  const filtered = activeTab === 'all' ? insights : insights.filter(i => i.category === activeTab);
  const tabs = ['all', 'player_improvement', 'strategy_adjustment', 'priority_focus'];

  // Generate practice plan from high-priority insights
  const practicePlan = insights
    .filter(i => i.priority === 'high' || i.priority === 'medium')
    .slice(0, 5)
    .map((i, idx) => ({
      title: i.title.length > 40 ? i.title.slice(0, 40) + '...' : i.title,
      time: i.priority === 'high' ? '20 min' : '15 min',
      priority: i.priority,
      done: false,
    }));

  return (
    <div style={{ display: 'flex', gap: 24 }}>
      {/* Main content */}
      <div style={{ flex: 1 }}>
        <h2 style={{ fontSize: 22, fontWeight: 700, color: '#ff4655', marginBottom: 6, textTransform: 'uppercase', letterSpacing: 2 }}>
          AI Coaching Insights
        </h2>
        <p style={{ color: '#5a6672', fontSize: 13, marginBottom: 20 }}>
          Powered by Gemini AI · Based on {seriesId ? 'match data analysis' : '0 rounds'}
        </p>

        {/* Tabs */}
        <div style={{ display: 'flex', gap: 6, marginBottom: 20 }}>
          {tabs.map(tab => (
            <button key={tab} onClick={() => setActiveTab(tab)} style={{
              background: activeTab === tab ? '#253545' : '#1a2634',
              border: activeTab === tab ? '1px solid #ff4655' : '1px solid #253545',
              borderRadius: 6, padding: '8px 16px', cursor: 'pointer',
              color: activeTab === tab ? '#ff4655' : '#8b978f', fontSize: 13, fontWeight: 600,
              display: 'flex', alignItems: 'center', gap: 6,
            }}>
              {tab === 'all' ? '📊' : CATEGORY_LABELS[tab]?.icon}
              {tab === 'all' ? 'All' : CATEGORY_LABELS[tab]?.label}
            </button>
          ))}
        </div>

        {/* Insight Cards */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {filtered.map((insight, i) => (
            <div key={i} style={{
              background: '#1f2d3d', borderRadius: 8, overflow: 'hidden',
              borderLeft: `4px solid ${PRIORITY_COLORS[insight.priority] || '#5a6672'}`,
            }}>
              <div style={{ padding: '16px 20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 8 }}>
                  <div style={{ fontWeight: 700, fontSize: 16, color: '#ece8e1' }}>{insight.title}</div>
                  <span style={{
                    fontSize: 10, padding: '3px 8px', borderRadius: 4, fontWeight: 700,
                    background: PRIORITY_COLORS[insight.priority] + '22',
                    color: PRIORITY_COLORS[insight.priority],
                    textTransform: 'uppercase', letterSpacing: 1, flexShrink: 0,
                  }}>{insight.priority}</span>
                </div>
                <p style={{ color: '#8b978f', fontSize: 14, lineHeight: 1.5, margin: 0 }}>{insight.description}</p>

                {/* Evidence */}
                {insight.evidence.length > 0 && (
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 12 }}>
                    {insight.evidence.map((ev, j) => (
                      <span key={j} style={{
                        background: '#0e1923', padding: '4px 10px', borderRadius: 4,
                        fontSize: 12, color: '#8b978f', border: '1px solid #253545',
                      }}>{ev}</span>
                    ))}
                  </div>
                )}
              </div>

              {/* Coaching Action */}
              <div style={{
                background: '#152030', padding: '12px 20px',
                borderTop: '1px solid #253545', display: 'flex', alignItems: 'center', gap: 8,
              }}>
                <span style={{ fontSize: 14 }}>📋</span>
                <span style={{ fontSize: 13, color: '#ecb22e', fontWeight: 600 }}>COACHING ACTION:</span>
                <span style={{ fontSize: 13, color: '#ece8e1' }}>
                  {insight.coaching_action || getCoachingAction(insight)}
                </span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Practice Plan Sidebar */}
      <div style={{ width: 260, flexShrink: 0 }}>
        <div style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, position: 'sticky', top: 24 }}>
          <h3 style={{ fontSize: 14, fontWeight: 700, color: '#ecb22e', textTransform: 'uppercase', letterSpacing: 1, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 8 }}>
            <span>📝</span> Practice Plan
          </h3>
          <p style={{ fontSize: 11, color: '#5a6672', marginBottom: 16 }}>Next scrim priorities</p>

          {practicePlan.map((item, i) => (
            <div key={i} style={{
              display: 'flex', alignItems: 'flex-start', gap: 10, padding: '10px 0',
              borderBottom: i < practicePlan.length - 1 ? '1px solid #253545' : 'none',
            }}>
              <div style={{
                width: 20, height: 20, borderRadius: 4, border: `2px solid ${PRIORITY_COLORS[item.priority]}`,
                flexShrink: 0, marginTop: 2,
              }} />
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, color: '#ece8e1', fontWeight: 600, lineHeight: 1.3 }}>{item.title}</div>
                <div style={{ fontSize: 11, color: '#5a6672', marginTop: 2 }}>{item.time}</div>
              </div>
            </div>
          ))}

          <div style={{
            marginTop: 16, padding: '10px 12px', background: '#0e1923', borderRadius: 6,
            fontSize: 12, color: '#5a6672', textAlign: 'center',
          }}>
            Total: ~{practicePlan.reduce((sum, p) => sum + parseInt(p.time), 0)} min session
          </div>
        </div>
      </div>
    </div>
  );
}

function getCoachingAction(insight: Insight): string {
  const title = insight.title.toLowerCase();
  if (title.includes('free death')) return 'Run 1v1 trading drills. Practice calling positions before peeking.';
  if (title.includes('operator') || title.includes('awp')) return 'Practice rifle-only scrims to build versatility.';
  if (title.includes('economy') || title.includes('buy')) return 'Review buy calls as a team. Assign an economy IGL.';
  if (title.includes('elimination')) return 'Practice post-plant setups and spike executes.';
  if (title.includes('pistol')) return 'Dedicate 10 min of warmup to pistol-only deathmatch.';
  if (title.includes('clutch')) return 'Run retake scenarios in custom games.';
  if (title.includes('first kill') || title.includes('entry')) return 'Review entry timing with flash/drone support.';
  if (title.includes('side') || title.includes('attack') || title.includes('defense')) return 'Focus next scrim on the weaker side. Run set plays.';
  return 'Review VOD of flagged rounds and discuss adjustments as a team.';
}
