"""Scenario Modeler - hypothetical outcome modeling."""
from ..models.data_models import ScenarioInput, ScenarioResult


class ScenarioModeler:
    def estimate_outcome(self, scenario: ScenarioInput, all_rounds: list) -> ScenarioResult:
        """Estimate win probability for a hypothetical scenario."""
        similar = self._find_similar_rounds(scenario, all_rounds)
        if not similar:
            return ScenarioResult(
                estimated_win_probability=0.5,
                actual_outcome="unknown",
                sample_size=0,
                confidence="low",
                similar_round_outcomes={"won": 0, "lost": 0},
            )

        wins = sum(1 for r in similar if r["won"])
        total = len(similar)
        prob = round(wins / total, 3)

        if total < 10:
            confidence = "low"
        elif total < 50:
            confidence = "medium"
        else:
            confidence = "high"

        # Find actual outcome for the specified round
        actual = "unknown"
        for r in all_rounds:
            if r.sequence_number == scenario.round_number:
                actual = "won" if r.winner_team_id else "lost"
                break

        return ScenarioResult(
            estimated_win_probability=prob,
            actual_outcome=actual,
            sample_size=total,
            confidence=confidence,
            similar_round_outcomes={"won": wins, "lost": total - wins},
        )

    def _find_similar_rounds(self, scenario: ScenarioInput, all_rounds: list) -> list:
        """Find historical rounds with similar conditions."""
        similar = []
        target_side = scenario.side
        target_phase = scenario.economy_phase

        for rnd in all_rounds:
            for tid, side in rnd.side.items():
                if side != target_side:
                    continue
                phase = rnd.economy_phase.get(tid, "")
                if phase != target_phase:
                    continue
                # Count alive players
                team_players = [p for i, p in enumerate(rnd.player_stats)
                                if i < len(rnd.player_stats) // 2]  # Simplified team split
                alive_count = sum(1 for p in team_players if (p.alive if hasattr(p, 'alive') else True))
                if alive_count == scenario.player_count_team:
                    similar.append({"round": rnd, "won": rnd.winner_team_id == tid})
        return similar
