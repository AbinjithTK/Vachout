import axios from 'axios';
import type {
  Tournament, SeriesSummary, PlayerProfile, TeamStrategySummary,
  EconomyAnalysis, GameReviewAgenda, Insight, ScenarioResult, MatchData
} from '../types';

const API_URL = import.meta.env.VITE_API_URL || 'https://ljun7rqyx7.execute-api.us-east-1.amazonaws.com/prod';

const api = axios.create({ baseURL: API_URL });

export const fetchTournaments = () =>
  api.get<Tournament[]>('/api/tournaments').then(r => r.data);

export const fetchTournamentSeries = (tournamentId: number) =>
  api.get<SeriesSummary[]>(`/api/tournaments/${tournamentId}/series`).then(r => r.data);

export const ingestSeries = (seriesId: number) =>
  api.post<{ status: string; data: MatchData }>(`/api/series/${seriesId}/ingest`).then(r => r.data);

export const fetchPlayers = (seriesId: number, teamId?: string) =>
  api.get<PlayerProfile[]>(`/api/series/${seriesId}/players`, { params: teamId ? { team_id: teamId } : {} }).then(r => r.data);

export const fetchPlayer = (seriesId: number, playerId: string) =>
  api.get<PlayerProfile>(`/api/series/${seriesId}/players/${playerId}`).then(r => r.data);

export const fetchStrategy = (seriesId: number, teamId?: string) =>
  api.get<TeamStrategySummary>(`/api/series/${seriesId}/strategy`, { params: teamId ? { team_id: teamId } : {} }).then(r => r.data);

export const fetchEconomy = (seriesId: number, teamId?: string) =>
  api.get<EconomyAnalysis>(`/api/series/${seriesId}/economy`, { params: teamId ? { team_id: teamId } : {} }).then(r => r.data);

export const fetchReview = (seriesId: number) =>
  api.get<GameReviewAgenda>(`/api/series/${seriesId}/review`).then(r => r.data);

export const fetchInsights = (seriesId: number) =>
  api.get<Insight[]>(`/api/series/${seriesId}/insights`).then(r => r.data);

export const postScenario = (seriesId: number, scenario: Record<string, unknown>) =>
  api.post<ScenarioResult>(`/api/series/${seriesId}/scenario`, scenario).then(r => r.data);

export const postChat = (seriesId: number, messages: { role: string; text: string }[]) =>
  api.post<{ reply: string; engine?: string }>('/api/chat', { series_id: seriesId, messages }).then(r => r.data);
