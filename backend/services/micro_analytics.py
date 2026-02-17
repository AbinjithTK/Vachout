"""Micro Analytics Engine - player-level metrics and mistake detection."""
import statistics
from ..models.data_models import (
    MatchData, PlayerProfile, Mistake, MistakeType, PlayerRoundStats
)


class MicroAnalyticsEngine:
    def analyze(self, match_data: MatchData, team_id: str = None) -> list:
        """Run full micro analysis, return PlayerProfiles."""
        player_ids = set()
        player_names = {}
        player_agents = {}

        for game in match_data.games:
            for rnd in game.rounds:
                for ps in rnd.player_stats:
                    if team_id:
                        # Check if player belongs to the target team
                        for tid, side in rnd.side.items():
                            if tid == team_id:
                                team_players = [p for p in rnd.player_stats
                                                if self._player_on_team(p, rnd, tid)]
                                if ps in team_players:
                                    player_ids.add(ps.player_id)
                                    player_names[ps.player_id] = ps.player_name
                                    if ps.agent_name:
                                        player_agents[ps.player_id] = (ps.agent_name, ps.agent_role)
                    else:
                        player_ids.add(ps.player_id)
                        player_names[ps.player_id] = ps.player_name
                        if ps.agent_name:
                            player_agents[ps.player_id] = (ps.agent_name, ps.agent_role)

        profiles = []
        all_rounds = [r for g in match_data.games for r in g.rounds]

        for pid in player_ids:
            kast = self.compute_kast(pid, all_rounds)
            stats = self.compute_player_stats(pid, all_rounds)
            weapon_profile = self.compute_weapon_profile(pid, match_data)
            multikills = self.compute_multikill_stats(pid, match_data)
            mistakes = self.detect_mistakes(pid, all_rounds)
            freq = self.compute_mistake_frequencies(mistakes, len(all_rounds))
            fd_impact = self.compute_free_death_impact(pid, all_rounds)

            agent_name, agent_role = player_agents.get(pid, ("", "unknown"))
            total_weapon_kills = sum(weapon_profile.values())
            op_kills = weapon_profile.get("Operator", 0)
            op_dep = op_kills / total_weapon_kills if total_weapon_kills > 0 else 0.0

            profiles.append(PlayerProfile(
                player_id=pid,
                player_name=player_names.get(pid, ""),
                agent_name=agent_name,
                agent_role=agent_role,
                kast=kast,
                kd_ratio=stats["kd_ratio"],
                headshot_pct=stats["headshot_pct"],
                first_kill_rate=stats["first_kill_rate"],
                first_death_rate=stats["first_death_rate"],
                clutch_success_rate=stats["clutch_success_rate"],
                weapon_profile=weapon_profile,
                operator_dependency=op_dep,
                multikills=multikills,
                mistakes=mistakes,
                mistake_frequencies=freq,
                free_death_round_loss_correlation=fd_impact,
                total_kills=stats["total_kills"],
                total_deaths=stats["total_deaths"],
                total_rounds=stats["total_rounds"],
            ))

        # Outlier detection
        self._detect_outliers(profiles)
        return profiles


    def _player_on_team(self, ps: PlayerRoundStats, rnd, team_id: str) -> bool:
        """Check if a player is on the given team in a round."""
        # Simple heuristic: check if player appears in the team's side of the round
        # We rely on the player stats being grouped by team in normalization
        return True  # Simplified - all players included

    def compute_kast(self, player_id: str, rounds: list) -> float:
        """Compute KAST percentage."""
        if not rounds:
            return 0.0
        kast_rounds = 0
        player_rounds = 0

        for rnd in rounds:
            ps = self._find_player(player_id, rnd.player_stats)
            if not ps:
                continue
            player_rounds += 1

            # K - Kill
            if ps.kills > 0:
                kast_rounds += 1
                continue
            # A - Assist
            if ps.kill_assists_given > 0:
                kast_rounds += 1
                continue
            # S - Survived
            if ps.alive:
                kast_rounds += 1
                continue
            # T - Traded (from kill events)
            if rnd.kill_events and self._was_traded(player_id, rnd.kill_events):
                kast_rounds += 1
                continue

        return kast_rounds / player_rounds if player_rounds > 0 else 0.0

    def _was_traded(self, player_id: str, kill_events: list) -> bool:
        """Check if player was traded (teammate killed their killer within 5s)."""
        death_event = None
        for e in kill_events:
            if str(e.get("victim_id")) == player_id:
                death_event = e
                break
        if not death_event:
            return False

        killer_id = str(death_event.get("killer_id", ""))
        death_ts = death_event.get("timestamp", "")
        if not death_ts or not killer_id:
            return False

        for e in kill_events:
            if str(e.get("victim_id")) == killer_id:
                trade_ts = e.get("timestamp", "")
                if trade_ts and death_ts:
                    try:
                        from datetime import datetime
                        dt_death = datetime.fromisoformat(death_ts.replace("Z", "+00:00"))
                        dt_trade = datetime.fromisoformat(trade_ts.replace("Z", "+00:00"))
                        diff = (dt_trade - dt_death).total_seconds()
                        if 0 <= diff <= 5:
                            return True
                    except (ValueError, TypeError):
                        pass
        return False

    def compute_player_stats(self, player_id: str, rounds: list) -> dict:
        """Compute core player stats from round data."""
        total_kills = 0
        total_deaths = 0
        total_headshots = 0
        total_rounds = 0
        first_kills = 0
        first_deaths = 0
        clutch_attempts = 0
        clutch_wins = 0

        for rnd in rounds:
            ps = self._find_player(player_id, rnd.player_stats)
            if not ps:
                continue
            total_rounds += 1
            total_kills += ps.kills
            total_deaths += ps.deaths
            total_headshots += ps.headshots

            # First kill/death from kill events
            if rnd.kill_events:
                first_event = rnd.kill_events[0] if rnd.kill_events else None
                if first_event:
                    if str(first_event.get("killer_id")) == player_id:
                        first_kills += 1
                    if str(first_event.get("victim_id")) == player_id:
                        first_deaths += 1

            # Clutch detection: last alive on team
            team_id = self._get_player_team(player_id, rnd)
            if team_id:
                teammates = [p for p in rnd.player_stats if self._get_player_team(p.player_id, rnd) == team_id]
                alive_teammates = [p for p in teammates if p.alive or p.player_id == player_id]
                dead_teammates = [p for p in teammates if not p.alive and p.player_id != player_id]
                if len(dead_teammates) >= 3 and ps.alive:
                    clutch_attempts += 1
                    if rnd.winner_team_id == team_id:
                        clutch_wins += 1

        kd = total_kills / max(total_deaths, 1)
        hs_pct = total_headshots / max(total_kills, 1)
        fk_rate = first_kills / max(total_rounds, 1)
        fd_rate = first_deaths / max(total_rounds, 1)
        clutch_rate = clutch_wins / max(clutch_attempts, 1) if clutch_attempts > 0 else 0.0

        return {
            "kd_ratio": round(kd, 2),
            "headshot_pct": round(min(hs_pct, 1.0), 3),
            "first_kill_rate": round(fk_rate, 3),
            "first_death_rate": round(fd_rate, 3),
            "clutch_success_rate": round(clutch_rate, 3),
            "total_kills": total_kills,
            "total_deaths": total_deaths,
            "total_rounds": total_rounds,
        }


    def compute_weapon_profile(self, player_id: str, match_data: MatchData) -> dict:
        """Aggregate weapon kills across all games."""
        weapon_kills = {}
        for game in match_data.games:
            gs = game.player_game_stats.get(player_id, {})
            for weapon, count in gs.get("weapon_kills", {}).items():
                weapon_kills[weapon] = weapon_kills.get(weapon, 0) + (count if isinstance(count, int) else 0)
            # Also aggregate from round-level data
            for rnd in game.rounds:
                ps = self._find_player(player_id, rnd.player_stats)
                if ps and ps.weapon_kills:
                    for weapon, count in ps.weapon_kills.items():
                        if isinstance(count, int):
                            weapon_kills[weapon] = weapon_kills.get(weapon, 0) + count
        return weapon_kills

    def compute_multikill_stats(self, player_id: str, match_data: MatchData) -> dict:
        """Extract multikill counts from game-level data."""
        result = {"2k": 0, "3k": 0, "4k": 0, "ace": 0}
        for game in match_data.games:
            gs = game.player_game_stats.get(player_id, {})
            mk = gs.get("multikills", {})
            if isinstance(mk, dict):
                result["2k"] += mk.get("2", mk.get("2k", 0))
                result["3k"] += mk.get("3", mk.get("3k", 0))
                result["4k"] += mk.get("4", mk.get("4k", 0))
                result["ace"] += mk.get("5", mk.get("ace", 0))
        return result

    def detect_mistakes(self, player_id: str, rounds: list) -> list:
        """Detect free deaths and economy mismanagement."""
        mistakes = []
        for rnd in rounds:
            ps = self._find_player(player_id, rnd.player_stats)
            if not ps:
                continue

            # Free death: died without K/A/S/T
            if not ps.alive and ps.kills == 0 and ps.kill_assists_given == 0:
                traded = self._was_traded(player_id, rnd.kill_events) if rnd.kill_events else False
                if not traded:
                    mistakes.append(Mistake(
                        round_id=rnd.round_id,
                        round_number=rnd.sequence_number,
                        player_id=player_id,
                        player_name=ps.player_name,
                        mistake_type=MistakeType.FREE_DEATH.value,
                        context=f"Died in round {rnd.sequence_number} without contributing (no kill, assist, or trade)",
                    ))

            # Economy mismanagement: loadout deviates >30% from team avg
            team_id = self._get_player_team(player_id, rnd)
            if team_id and team_id in rnd.team_loadout:
                team_avg = rnd.team_loadout[team_id]
                if team_avg > 0 and abs(ps.loadout_value - team_avg) / team_avg > 0.3:
                    direction = "over-buying" if ps.loadout_value > team_avg else "under-buying"
                    mistakes.append(Mistake(
                        round_id=rnd.round_id,
                        round_number=rnd.sequence_number,
                        player_id=player_id,
                        player_name=ps.player_name,
                        mistake_type=MistakeType.ECONOMY_MISMANAGEMENT.value,
                        context=f"Round {rnd.sequence_number}: {direction} (player: {ps.loadout_value}, team avg: {team_avg})",
                    ))
        return mistakes

    def compute_mistake_frequencies(self, mistakes: list, total_rounds: int) -> dict:
        freq = {}
        if total_rounds == 0:
            return freq
        for m in mistakes:
            mt = m.mistake_type if isinstance(m, Mistake) else m.get("mistake_type", "")
            freq[mt] = freq.get(mt, 0) + 1
        return {k: round(v / total_rounds, 3) for k, v in freq.items()}

    def compute_free_death_impact(self, player_id: str, rounds: list) -> float:
        """% of rounds lost when this player has a free death."""
        fd_rounds = 0
        fd_lost = 0
        for rnd in rounds:
            ps = self._find_player(player_id, rnd.player_stats)
            if not ps:
                continue
            if not ps.alive and ps.kills == 0 and ps.kill_assists_given == 0:
                traded = self._was_traded(player_id, rnd.kill_events) if rnd.kill_events else False
                if not traded:
                    fd_rounds += 1
                    team_id = self._get_player_team(player_id, rnd)
                    if team_id and rnd.winner_team_id != team_id:
                        fd_lost += 1
        return round(fd_lost / max(fd_rounds, 1), 3)

    def _detect_outliers(self, profiles: list):
        """Flag players with free death rate > mean + 1 std dev."""
        fd_rates = [p.mistake_frequencies.get(MistakeType.FREE_DEATH.value, 0) for p in profiles]
        if len(fd_rates) < 2:
            return
        mean = statistics.mean(fd_rates)
        stdev = statistics.stdev(fd_rates)
        for p in profiles:
            rate = p.mistake_frequencies.get(MistakeType.FREE_DEATH.value, 0)
            p.is_outlier[MistakeType.FREE_DEATH.value] = rate > mean + stdev

    def _find_player(self, player_id: str, player_stats: list):
        for ps in player_stats:
            pid = ps.player_id if isinstance(ps, PlayerRoundStats) else ps.get("player_id")
            if str(pid) == str(player_id):
                return ps
        return None

    def _get_player_team(self, player_id: str, rnd) -> str:
        """Determine which team a player belongs to in a round."""
        # Use side mapping - players are ordered by team in normalization
        team_ids = list(rnd.side.keys())
        if len(team_ids) < 2:
            return team_ids[0] if team_ids else ""
        mid = len(rnd.player_stats) // 2
        for i, ps in enumerate(rnd.player_stats):
            pid = ps.player_id if isinstance(ps, PlayerRoundStats) else ps.get("player_id")
            if str(pid) == str(player_id):
                return team_ids[0] if i < mid else team_ids[1]
        return ""
