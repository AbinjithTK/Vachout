export type EconomyPhase = 'pistol' | 'eco' | 'half_buy' | 'force_buy' | 'full_buy';
export type WinType = 'bombExploded' | 'bombDefused' | 'opponentEliminated' | 'timeExpired';
export type Side = 'attack' | 'defense';
export type MistakeType = 'free_death' | 'economy_mismanagement';
export type InsightCategory = 'player_improvement' | 'strategy_adjustment' | 'priority_focus';
export type Priority = 'high' | 'medium' | 'low';
export type AgentRole = 'duelist' | 'controller' | 'initiator' | 'sentinel';

export interface Tournament {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
}

export interface SeriesSummary {
  id: number;
  start_time: string;
  teams: { id: string; name: string; score: number; won: boolean }[];
  tournament_name: string;
}

export interface PlayerProfile {
  player_id: string;
  player_name: string;
  agent_name: string;
  agent_role: AgentRole;
  kast: number;
  kd_ratio: number;
  headshot_pct: number;
  first_kill_rate: number;
  first_death_rate: number;
  clutch_success_rate: number;
  weapon_profile: Record<string, number>;
  operator_dependency: number;
  multikills: Record<string, number>;
  mistakes: Mistake[];
  mistake_frequencies: Record<string, number>;
  is_outlier: Record<string, boolean>;
  free_death_round_loss_correlation: number;
  total_kills: number;
  total_deaths: number;
  total_rounds: number;
}

export interface Mistake {
  round_id: string;
  round_number: number;
  player_id: string;
  player_name: string;
  mistake_type: MistakeType;
  context: string;
}

export interface TeamStrategySummary {
  round_type_win_rates: Record<string, number>;
  site_preferences: Record<string, { site_name: string; attack_count: number; win_count: number; win_rate: number }>;
  agent_compositions: { map_name: string; agents: string[]; games_played: number; win_rate: number }[];
  economy_analysis: EconomyAnalysis;
  per_map_breakdown: Record<string, unknown>;
  half_side_performance: Record<string, { attack_win_rate: number; defense_win_rate: number }>;
  win_type_distribution: Record<string, number>;
}

export interface EconomyAnalysis {
  phase_win_rates: Record<string, number>;
  buy_deviations: { round: number; player: string; player_loadout: number; team_avg: number }[];
  pistol_impact: { pistol_win_rate: number; win_rate_after_pistol_win: number; win_rate_after_pistol_loss: number };
  money_trend: { round: number; team_money: number; team_loadout: number; team_net_worth: number }[];
}

export interface GameReviewAgenda {
  series_id: string;
  sections: Record<string, { title: string; round_reference: string; description: string; data_points: string[]; coaching_action?: string }[]>;
  impactful_rounds: number[];
  match_narrative?: string;
  practice_priorities?: string[];
}

export interface Insight {
  title: string;
  description: string;
  evidence: string[];
  category: InsightCategory;
  priority: Priority;
  coaching_action?: string;
}

export interface ScenarioResult {
  estimated_win_probability: number;
  actual_outcome: string;
  sample_size: number;
  confidence: string;
  similar_round_outcomes: Record<string, number>;
}

export interface MatchData {
  series_id: string;
  started_at: string;
  finished_at: string;
  teams: Record<string, { name: string; won: boolean; score: number }>;
  games: GameRecord[];
}

export interface GameRecord {
  game_id: string;
  sequence_number: number;
  map_name: string;
  teams: Record<string, { name: string; side: string; won: boolean; score: number }>;
  rounds: RoundRecord[];
}

export interface RoundRecord {
  round_id: string;
  sequence_number: number;
  winner_team_id: string;
  win_type: string;
  side: Record<string, string>;
  economy_phase: Record<string, EconomyPhase>;
  player_stats: PlayerRoundStats[];
}

export interface PlayerRoundStats {
  player_id: string;
  player_name: string;
  agent_name: string;
  kills: number;
  deaths: number;
  headshots: number;
  alive: boolean;
  money: number;
  loadout_value: number;
  weapon_kills: Record<string, number>;
}
