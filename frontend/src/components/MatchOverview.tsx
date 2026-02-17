import type { MatchData, GameRecord, RoundRecord } from '../types';

interface Props { matchData: MatchData | null; }

export default function MatchOverview({ matchData }: Props) {
  if (!matchData) return <div style={{ color: '#8b978f', padding: 40, textAlign: 'center' }}>No match data loaded. Go back and select a series.</div>;

  const teamEntries = Object.entries(matchData.teams);
  const [teamAId, teamA] = teamEntries[0] || ['', { name: '', score: 0, won: false }];
  const [teamBId, teamB] = teamEntries[1] || ['', { name: '', score: 0, won: false }];

  // Compute momentum for each game
  const computeMomentum = (game: GameRecord) => {
    let scoreA = 0, scoreB = 0;
    const points: { round: number; diff: number; streak: number; phase: string }[] = [];
    let streak = 0;
    let lastWinner = '';

    for (const rnd of game.rounds) {
      if (rnd.winner_team_id === teamAId) { scoreA++; streak = lastWinner === teamAId ? streak + 1 : 1; }
      else { scoreB++; streak = lastWinner === teamBId ? streak + 1 : -1; }
      lastWinner = rnd.winner_team_id;
      const phase = rnd.sequence_number <= 12 ? 'first' : 'second';
      points.push({ round: rnd.sequence_number, diff: scoreA - scoreB, streak, phase });
    }
    return { points, finalA: scoreA, finalB: scoreB };
  };

  // Find key moments in a game
  const findKeyMoments = (game: GameRecord) => {
    const moments: { round: number; type: string; description: string }[] = [];
    let scoreA = 0, scoreB = 0, streakCount = 0, lastWinner = '';

    for (const rnd of game.rounds) {
      const prevDiff = scoreA - scoreB;
      if (rnd.winner_team_id === teamAId) scoreA++; else scoreB++;
      const newDiff = scoreA - scoreB;

      // Lead change
      if ((prevDiff > 0 && newDiff <= 0) || (prevDiff < 0 && newDiff >= 0)) {
        const taker = rnd.winner_team_id === teamAId ? teamA.name : teamB.name;
        moments.push({ round: rnd.sequence_number, type: 'lead_change', description: `${taker} takes the lead` });
      }

      // Streak detection
      if (rnd.winner_team_id === lastWinner) { streakCount++; } else { streakCount = 1; }
      if (streakCount === 4) {
        const streaker = rnd.winner_team_id === teamAId ? teamA.name : teamB.name;
        moments.push({ round: rnd.sequence_number, type: 'streak', description: `${streaker} on a 4-round streak` });
      }
      lastWinner = rnd.winner_team_id;

      // Half transition
      if (rnd.sequence_number === 12) {
        moments.push({ round: 12, type: 'half', description: `Half: ${scoreA}-${scoreB}` });
      }
    }
    return moments;
  };

  // Generate match narrative
  const generateNarrative = () => {
    const stories: string[] = [];
    const winner = teamA.won ? teamA.name : teamB.name;
    const loser = teamA.won ? teamB.name : teamA.name;
    const winScore = Math.max(teamA.score, teamB.score);
    const loseScore = Math.min(teamA.score, teamB.score);

    if (winScore === 2 && loseScore === 0) stories.push(`${winner} dominated with a clean 2-0 sweep.`);
    else if (winScore === 2 && loseScore === 1) stories.push(`${winner} edged out ${loser} in a tight 2-1 series.`);

    for (const game of matchData.games) {
      const m = computeMomentum(game);
      const closeness = Math.abs(m.finalA - m.finalB);
      if (closeness <= 2) stories.push(`${game.map_name} was a nail-biter (${m.finalA}-${m.finalB}).`);
      if (game.rounds.length > 24) stories.push(`${game.map_name} went to overtime.`);
    }
    return stories.join(' ');
  };

  // Momentum chart SVG
  const MomentumChart = ({ game }: { game: GameRecord }) => {
    const { points } = computeMomentum(game);
    if (points.length === 0) return null;
    const maxDiff = Math.max(...points.map(p => Math.abs(p.diff)), 3);
    const w = 600, h = 160, pad = 30;
    const midY = h / 2;
    const xScale = (w - pad * 2) / Math.max(points.length - 1, 1);
    const yScale = (h / 2 - 20) / maxDiff;

    const pathD = points.map((p, i) => {
      const x = pad + i * xScale;
      const y = midY - p.diff * yScale;
      return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
    }).join(' ');

    // Area fill
    const areaAbove = points.map((p, i) => {
      const x = pad + i * xScale;
      const y = Math.min(midY, midY - p.diff * yScale);
      return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
    }).join(' ') + ` L ${pad + (points.length - 1) * xScale} ${midY} L ${pad} ${midY} Z`;

    const areaBelow = points.map((p, i) => {
      const x = pad + i * xScale;
      const y = Math.max(midY, midY - p.diff * yScale);
      return `${i === 0 ? 'M' : 'L'} ${x} ${y}`;
    }).join(' ') + ` L ${pad + (points.length - 1) * xScale} ${midY} L ${pad} ${midY} Z`;

    return (
      <svg width="100%" viewBox={`0 0 ${w} ${h}`} style={{ display: 'block' }}>
        <defs>
          <linearGradient id={`gradA-${game.game_id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#00d4aa" stopOpacity="0.3" />
            <stop offset="100%" stopColor="#00d4aa" stopOpacity="0" />
          </linearGradient>
          <linearGradient id={`gradB-${game.game_id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#ff4655" stopOpacity="0" />
            <stop offset="100%" stopColor="#ff4655" stopOpacity="0.3" />
          </linearGradient>
        </defs>
        {/* Center line */}
        <line x1={pad} y1={midY} x2={w - pad} y2={midY} stroke="#5a6672" strokeDasharray="4 4" strokeWidth="1" />
        {/* Half marker */}
        {points.length > 12 && <line x1={pad + 11 * xScale} y1={10} x2={pad + 11 * xScale} y2={h - 10} stroke="#ecb22e" strokeDasharray="3 3" strokeWidth="1" opacity="0.5" />}
        {/* Area fills */}
        <path d={areaAbove} fill={`url(#gradA-${game.game_id})`} />
        <path d={areaBelow} fill={`url(#gradB-${game.game_id})`} />
        {/* Line */}
        <path d={pathD} fill="none" stroke="#ece8e1" strokeWidth="2.5" strokeLinejoin="round" />
        {/* Dots */}
        {points.map((p, i) => (
          <circle key={i} cx={pad + i * xScale} cy={midY - p.diff * yScale} r="3.5"
            fill={p.diff > 0 ? '#00d4aa' : p.diff < 0 ? '#ff4655' : '#ecb22e'} stroke="#0e1923" strokeWidth="1.5" />
        ))}
        {/* Labels */}
        <text x={5} y={20} fill="#00d4aa" fontSize="10" fontWeight="600">{teamA.name}</text>
        <text x={5} y={h - 8} fill="#ff4655" fontSize="10" fontWeight="600">{teamB.name}</text>
        <text x={w - pad} y={midY - 6} fill="#5a6672" fontSize="9" textAnchor="end">EVEN</text>
      </svg>
    );
  };

  return (
    <div>
      <h2 style={{ fontSize: 24, fontWeight: 700, color: '#ff4655', marginBottom: 8, textTransform: 'uppercase', letterSpacing: 2 }}>
        Match Story
      </h2>

      {/* Narrative */}
      <p style={{ color: '#8b978f', fontSize: 15, marginBottom: 24, lineHeight: 1.6, fontStyle: 'italic' }}>
        {generateNarrative()}
      </p>

      {/* Scoreboard */}
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 40, marginBottom: 30, position: 'relative' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 28, fontWeight: 700, color: teamA.won ? '#00d4aa' : '#ece8e1' }}>{teamA.name}</div>
          <div style={{ fontSize: 48, fontWeight: 700, color: teamA.won ? '#00d4aa' : '#5a6672' }}>{teamA.score}</div>
        </div>
        <span style={{ color: '#5a6672', fontSize: 20, fontWeight: 600 }}>VS</span>
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 28, fontWeight: 700, color: teamB.won ? '#00d4aa' : '#ece8e1' }}>{teamB.name}</div>
          <div style={{ fontSize: 48, fontWeight: 700, color: teamB.won ? '#00d4aa' : '#5a6672' }}>{teamB.score}</div>
        </div>
      </div>

      {/* Per-game breakdown */}
      {matchData.games.map(game => {
        const moments = findKeyMoments(game);
        const { finalA, finalB } = computeMomentum(game);
        const gameTeamA = Object.entries(game.teams).find(([tid]) => tid === teamAId);
        const gameTeamB = Object.entries(game.teams).find(([tid]) => tid === teamBId);

        return (
          <div key={game.game_id} style={{ background: '#1f2d3d', borderRadius: 8, padding: 20, marginBottom: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h3 style={{ fontSize: 18, fontWeight: 600 }}>
                Map {game.sequence_number}: <span style={{ color: '#ff4655' }}>{game.map_name}</span>
              </h3>
              <div style={{ display: 'flex', gap: 16 }}>
                <span style={{ color: gameTeamA?.[1].won ? '#00d4aa' : '#8b978f', fontWeight: 600 }}>
                  {teamA.name}: {finalA}
                </span>
                <span style={{ color: gameTeamB?.[1].won ? '#00d4aa' : '#8b978f', fontWeight: 600 }}>
                  {teamB.name}: {finalB}
                </span>
              </div>
            </div>

            {/* Momentum Chart */}
            <div style={{ marginBottom: 12 }}>
              <MomentumChart game={game} />
            </div>

            {/* Round Timeline */}
            <div style={{ display: 'flex', gap: 3, flexWrap: 'wrap', marginBottom: 12 }}>
              {game.rounds.map(rnd => {
                const won = rnd.winner_team_id === teamAId;
                const side = rnd.side[teamAId];
                const isKeyRound = moments.some(m => m.round === rnd.sequence_number && m.type !== 'half');
                return (
                  <div key={rnd.round_id} title={`Round ${rnd.sequence_number} - ${rnd.win_type || 'unknown'}`} style={{
                    width: 28, height: 28, borderRadius: 4, display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 11, fontWeight: 600, cursor: 'pointer', position: 'relative',
                    background: won ? (side === 'attack' ? '#ff465533' : '#00d4aa33') : '#1a263433',
                    border: isKeyRound ? '2px solid #ecb22e' : `1px solid ${won ? (side === 'attack' ? '#ff4655' : '#00d4aa') : '#5a6672'}`,
                    color: won ? '#ece8e1' : '#5a6672',
                  }}>
                    {rnd.sequence_number}
                  </div>
                );
              })}
            </div>

            {/* Key Moments */}
            {moments.length > 0 && (
              <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                {moments.filter(m => m.type !== 'half').map((m, i) => (
                  <span key={i} style={{
                    background: m.type === 'lead_change' ? '#ecb22e22' : '#ff465522',
                    border: `1px solid ${m.type === 'lead_change' ? '#ecb22e' : '#ff4655'}`,
                    padding: '4px 10px', borderRadius: 4, fontSize: 12,
                    color: m.type === 'lead_change' ? '#ecb22e' : '#ff4655',
                  }}>
                    R{m.round}: {m.description}
                  </span>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
