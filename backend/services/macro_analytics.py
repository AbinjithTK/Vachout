"""Macro Analytics Engine - team-level strategy and economy analysis."""
from ..models.data_models import (
    MatchData, TeamStrategySummary, SiteStats, CompositionStats,
    PistolImpact, EconomyAnalysis, EconomyPhase
)


class MacroAnalyticsEngine:
    def analyze(self, match_data: MatchData, team_id: str = None) -> TeamStrategySummary:
        """Run full macro analysis."""
        all_rounds = [r for g in match_data.games for r in g.rounds]

        return TeamStrategySummary(
            round_type_win_rates=self.compute_round_type_win_rates(all_rounds, team_id),
            site_preferences=self.compute_site_preferences(all_rounds, team_id),
            agent_compositions=self.compute_agent_composition_stats(match_data, team_id),
            economy_analysis=self.analyze_economy(all_rounds, team_id),
            per_map_breakdown=self.compute_per_map_breakdown(match_data, team_id),
            half_side_performance=self.compute_half_side_performance(match_data, team_id),
            win_type_distribution=self.compute_win_type_distribution(all_rounds, team_id),
        )

    def compute_round_type_win_rates(self, rounds: list, team_id: str = None) -> dict:
        """Win rates per economy phase."""
        phase_counts = {}
        phase_wins = {}
        for rnd in rounds:
            for tid, phase in rnd.economy_phase.items():
                if team_id and tid != team_id:
                    continue
                phase_counts[phase] = phase_counts.get(phase, 0) + 1
                if rnd.winner_team_id == tid:
                    phase_wins[phase] = phase_wins.get(phase, 0) + 1
        return {p: round(phase_wins.get(p, 0) / c, 3) for p, c in phase_counts.items() if c > 0}

    def compute_site_preferences(self, rounds: list, team_id: str = None) -> dict:
        """Attack site preferences from bomb_site data."""
        sites = {}
        for rnd in rounds:
            if not rnd.bomb_site:
                continue
            # Only count attack rounds for the team
            for tid, side in rnd.side.items():
                if team_id and tid != team_id:
                    continue
                if side == "attack":
                    site = rnd.bomb_site
                    if site not in sites:
                        sites[site] = SiteStats(site_name=site)
                    sites[site].attack_count += 1
                    if rnd.winner_team_id == tid:
                        sites[site].win_count += 1
        for s in sites.values():
            s.win_rate = round(s.win_count / max(s.attack_count, 1), 3)
        return sites


    def compute_agent_composition_stats(self, match_data: MatchData, team_id: str = None) -> list:
        """Track agent compositions per map with win rates."""
        comp_map = {}  # (map_name, tuple(sorted agents)) -> {played, won}
        for game in match_data.games:
            for tid, tdata in game.teams.items():
                if team_id and tid != team_id:
                    continue
                agents = []
                for pid, pgs in game.player_game_stats.items():
                    if pgs.get("agent_name"):
                        agents.append(pgs["agent_name"])
                if not agents:
                    continue
                key = (game.map_name, tuple(sorted(agents)))
                if key not in comp_map:
                    comp_map[key] = {"played": 0, "won": 0}
                comp_map[key]["played"] += 1
                if tdata.get("won"):
                    comp_map[key]["won"] += 1

        result = []
        for (map_name, agents), data in comp_map.items():
            result.append(CompositionStats(
                map_name=map_name,
                agents=list(agents),
                games_played=data["played"],
                win_rate=round(data["won"] / max(data["played"], 1), 3),
            ))
        return result

    def analyze_economy(self, rounds: list, team_id: str = None) -> EconomyAnalysis:
        """Full economy analysis."""
        phase_wr = self.compute_round_type_win_rates(rounds, team_id)
        deviations = self._detect_buy_deviations(rounds, team_id)
        pistol = self.compute_pistol_impact(rounds, team_id)
        trend = self._compute_money_trend(rounds, team_id)

        return EconomyAnalysis(
            phase_win_rates=phase_wr,
            buy_deviations=deviations,
            pistol_impact=pistol,
            money_trend=trend,
        )

    def compute_pistol_impact(self, rounds: list, team_id: str = None) -> PistolImpact:
        """Pistol round (seq 1, 13) win rate and impact on subsequent rounds."""
        pistol_played = 0
        pistol_won = 0
        after_win_played = 0
        after_win_won = 0
        after_loss_played = 0
        after_loss_won = 0

        sorted_rounds = sorted(rounds, key=lambda r: r.sequence_number)
        pistol_seqs = {1, 13}

        for i, rnd in enumerate(sorted_rounds):
            if rnd.sequence_number not in pistol_seqs:
                continue
            for tid in rnd.side:
                if team_id and tid != team_id:
                    continue
                pistol_played += 1
                won_pistol = rnd.winner_team_id == tid
                if won_pistol:
                    pistol_won += 1

                # Check next 2-3 rounds
                for j in range(i + 1, min(i + 4, len(sorted_rounds))):
                    next_rnd = sorted_rounds[j]
                    if next_rnd.sequence_number in pistol_seqs:
                        break
                    if won_pistol:
                        after_win_played += 1
                        if next_rnd.winner_team_id == tid:
                            after_win_won += 1
                    else:
                        after_loss_played += 1
                        if next_rnd.winner_team_id == tid:
                            after_loss_won += 1

        return PistolImpact(
            pistol_win_rate=round(pistol_won / max(pistol_played, 1), 3),
            win_rate_after_pistol_win=round(after_win_won / max(after_win_played, 1), 3),
            win_rate_after_pistol_loss=round(after_loss_won / max(after_loss_played, 1), 3),
        )

    def _detect_buy_deviations(self, rounds: list, team_id: str = None) -> list:
        """Detect rounds where player loadout deviates >30% from team avg."""
        deviations = []
        for rnd in rounds:
            for tid, avg_loadout in rnd.team_loadout.items():
                if team_id and tid != team_id:
                    continue
                if avg_loadout == 0:
                    continue
                for ps in rnd.player_stats:
                    lv = ps.loadout_value if hasattr(ps, 'loadout_value') else ps.get("loadout_value", 0)
                    if abs(lv - avg_loadout) / avg_loadout > 0.3:
                        pname = ps.player_name if hasattr(ps, 'player_name') else ps.get("player_name", "")
                        deviations.append({
                            "round": rnd.sequence_number,
                            "player": pname,
                            "player_loadout": lv,
                            "team_avg": avg_loadout,
                        })
        return deviations

    def _compute_money_trend(self, rounds: list, team_id: str = None) -> list:
        """Track money/loadout/networth across rounds."""
        trend = []
        for rnd in sorted(rounds, key=lambda r: r.sequence_number):
            for tid in rnd.team_money:
                if team_id and tid != team_id:
                    continue
                trend.append({
                    "round": rnd.sequence_number,
                    "team_money": rnd.team_money.get(tid, 0),
                    "team_loadout": rnd.team_loadout.get(tid, 0),
                    "team_net_worth": rnd.team_net_worth.get(tid, 0),
                })
        return trend


    def compute_per_map_breakdown(self, match_data: MatchData, team_id: str = None) -> dict:
        """Per-map strategy breakdown."""
        breakdown = {}
        for game in match_data.games:
            map_name = game.map_name
            rounds = game.rounds
            breakdown[map_name] = {
                "round_type_win_rates": self.compute_round_type_win_rates(rounds, team_id),
                "win_type_distribution": self.compute_win_type_distribution(rounds, team_id),
                "site_preferences": {k: v.to_dict() for k, v in self.compute_site_preferences(rounds, team_id).items()},
            }
        return breakdown

    def compute_half_side_performance(self, match_data: MatchData, team_id: str = None) -> dict:
        """Attack vs defense win rates per map."""
        result = {}
        for game in match_data.games:
            atk_played = 0
            atk_won = 0
            def_played = 0
            def_won = 0
            for rnd in game.rounds:
                for tid, side in rnd.side.items():
                    if team_id and tid != team_id:
                        continue
                    if side == "attack":
                        atk_played += 1
                        if rnd.winner_team_id == tid:
                            atk_won += 1
                    elif side == "defense":
                        def_played += 1
                        if rnd.winner_team_id == tid:
                            def_won += 1
            result[game.map_name] = {
                "attack_win_rate": round(atk_won / max(atk_played, 1), 3),
                "defense_win_rate": round(def_won / max(def_played, 1), 3),
                "attack_rounds": atk_played,
                "defense_rounds": def_played,
            }
        return result

    def compute_win_type_distribution(self, rounds: list, team_id: str = None) -> dict:
        """Distribution of win types."""
        dist = {}
        total = 0
        for rnd in rounds:
            if team_id and rnd.winner_team_id != team_id:
                continue
            wt = rnd.win_type
            if wt:
                dist[wt] = dist.get(wt, 0) + 1
                total += 1
        if total > 0:
            dist = {k: round(v / total, 3) for k, v in dist.items()}
        return dist
