"""Insight Generator — AI coaching via Gemini REST API (no SDK needed)."""
import json
from .gemini_client import GeminiClient
from ..models.data_models import (
    GameReviewAgenda, AgendaItem, Insight, InsightCategory, Priority
)


class InsightGenerator:
    def __init__(self, gemini_api_key: str):
        self.gemini = GeminiClient(gemini_api_key, model="gemini-2.0-flash")

    def generate_game_review(self, match_data, player_profiles, strategy_summary):
        prompt = self._build_review_prompt(match_data, player_profiles, strategy_summary)
        try:
            print("[VACHOUT] Calling Gemini REST for game review...")
            text = self.gemini.generate(prompt, temperature=0.4)
            print("[VACHOUT] Gemini review OK, len=" + str(len(text)))
            return self._parse_review_response(text, match_data.series_id)
        except Exception as e:
            print("[VACHOUT] Gemini review failed: " + str(e))
            return self._fallback_review(match_data, player_profiles, strategy_summary)

    def generate_insights(self, player_profiles, strategy_summary):
        prompt = self._build_insights_prompt(player_profiles, strategy_summary)
        try:
            print("[VACHOUT] Calling Gemini REST for insights...")
            text = self.gemini.generate(prompt, temperature=0.4)
            print("[VACHOUT] Gemini insights OK, len=" + str(len(text)))
            return self._parse_insights_response(text)
        except Exception as e:
            print("[VACHOUT] Gemini insights failed: " + str(e))
            return self._fallback_template_insights(player_profiles, strategy_summary)

    def generate_chat_response(self, messages, context):
        ctx_str = json.dumps(context, default=str)[:3000]
        system = (
            "You are VACHOUT, an elite Valorant esports AI coach. "
            "You have access to this match data:\n\n"
            + ctx_str + "\n\n"
            "Answer questions like a coach talking to players. "
            "Be specific with names and numbers. Keep answers concise (2-4 sentences). "
            "If asked about drills, give time-boxed activities."
        )
        chat_msgs = [{"role": "user", "text": system}]
        chat_msgs.append({"role": "model", "text": "Got it. I'm VACHOUT, your AI coach. Ask me anything about this match."})
        for m in messages[-6:]:
            chat_msgs.append({"role": m.get("role", "user"), "text": m.get("text", "")})
        try:
            return self.gemini.chat(chat_msgs, temperature=0.7, max_tokens=512)
        except Exception as e:
            return "Coach is thinking... (API temporarily unavailable)"

    def _build_review_prompt(self, match_data, profiles, strategy):
        profile_summary = []
        for p in profiles:
            d = p.to_dict() if hasattr(p, 'to_dict') else p
            profile_summary.append({
                "name": d.get("player_name"), "agent": d.get("agent_name"),
                "kast": d.get("kast"), "kd": d.get("kd_ratio"), "hs": d.get("headshot_pct"),
                "free_death_impact": d.get("free_death_round_loss_correlation"),
                "mistakes": len(d.get("mistakes", [])),
                "first_kill_rate": d.get("first_kill_rate"),
                "first_death_rate": d.get("first_death_rate"),
            })
        strat = strategy.to_dict() if hasattr(strategy, 'to_dict') else strategy
        prompt = "You are a Valorant esports head coach running a post-match VOD review.\n\n"
        prompt += "Player Profiles: " + json.dumps(profile_summary) + "\n"
        prompt += "Strategy Summary: " + json.dumps(strat, default=str) + "\n\n"
        prompt += 'Return ONLY valid JSON:\n'
        prompt += '{"match_narrative": "2-3 sentence story of the match",'
        prompt += '"sections": {"pistol_rounds": [{"title": "...", "round_reference": "Round X", "description": "...", "data_points": ["..."], "coaching_action": "Specific drill"}],'
        prompt += '"economy_management": [...], "key_rounds": [...], "player_focus": [...]},'
        prompt += '"impactful_rounds": [1, 5, 13],'
        prompt += '"practice_priorities": ["Top priority", "Second", "Third"]}\n'
        prompt += "Be specific with player names and stats. coaching_action = concrete time-boxed drill."
        return prompt

    def _build_insights_prompt(self, profiles, strategy):
        profile_summary = []
        for p in profiles:
            d = p.to_dict() if hasattr(p, 'to_dict') else p
            profile_summary.append({
                "name": d.get("player_name"), "agent": d.get("agent_name"),
                "kast": d.get("kast"), "kd": d.get("kd_ratio"),
                "hs": d.get("headshot_pct"), "op_dep": d.get("operator_dependency"),
                "free_death_impact": d.get("free_death_round_loss_correlation"),
                "mistakes": len(d.get("mistakes", [])),
                "first_kill_rate": d.get("first_kill_rate"),
                "first_death_rate": d.get("first_death_rate"),
                "clutch_success_rate": d.get("clutch_success_rate"),
            })
        strat = strategy.to_dict() if hasattr(strategy, 'to_dict') else strategy
        prompt = "You are a Valorant esports head coach. Turn data into decisions.\n\n"
        prompt += "Player Profiles: " + json.dumps(profile_summary) + "\n"
        prompt += "Strategy: " + json.dumps(strat, default=str) + "\n\n"
        prompt += 'Return ONLY valid JSON array:\n'
        prompt += '[{"title": "...", "description": "WHY it matters", "evidence": ["stat"], '
        prompt += '"category": "player_improvement|strategy_adjustment|priority_focus", '
        prompt += '"priority": "high|medium|low", '
        prompt += '"coaching_action": "Concrete drill with time"}]\n'
        prompt += "Generate 5-8 insights. Reference specific player names and numbers."
        return prompt

    def _parse_review_response(self, text, series_id):
        try:
            clean = text.strip()
            if clean.startswith("```"):
                clean = clean.split("\n", 1)[1].rsplit("```", 1)[0]
            data = json.loads(clean)
            sections = {}
            for section_name, items in data.get("sections", {}).items():
                sections[section_name] = [AgendaItem.from_dict(i) for i in items]
            impactful = data.get("impactful_rounds", [1, 5, 13])[:5]
            if len(impactful) < 3:
                impactful = [1, 5, 13]
            return GameReviewAgenda(
                series_id=series_id, sections=sections, impactful_rounds=impactful,
                match_narrative=data.get("match_narrative", ""),
                practice_priorities=data.get("practice_priorities", []),
            )
        except Exception as e:
            print("[VACHOUT] Parse review failed: " + str(e))
            return self._fallback_review_empty(series_id)

    def _parse_insights_response(self, text):
        try:
            clean = text.strip()
            if clean.startswith("```"):
                clean = clean.split("\n", 1)[1].rsplit("```", 1)[0]
            data = json.loads(clean)
            insights = []
            for i in data:
                ins = Insight.from_dict(i)
                ins.coaching_action = i.get("coaching_action", "")
                insights.append(ins)
            return insights
        except Exception as e:
            print("[VACHOUT] Parse insights failed: " + str(e))
            return []

    def _fallback_review_empty(self, series_id):
        return GameReviewAgenda(
            series_id=series_id,
            sections={"general": [AgendaItem(title="Review needed", round_reference="All",
                      description="Manual review recommended", data_points=["AI temporarily unavailable"])]},
            impactful_rounds=[1, 5, 13],
        )

    def _fallback_review(self, match_data, profiles, strategy):
        strat = strategy.to_dict() if hasattr(strategy, 'to_dict') else strategy
        sorted_p = sorted(profiles, key=lambda p: len(p.mistakes), reverse=True)
        team_names = [t.get("name", "Team") for t in match_data.teams.values()]
        winner = next((t.get("name") for t in match_data.teams.values() if t.get("won")), team_names[0])
        loser = next((t.get("name") for t in match_data.teams.values() if not t.get("won")), team_names[-1])
        scores = [t.get("score", 0) for t in match_data.teams.values()]
        narrative = winner + " took the series " + str(max(scores)) + "-" + str(min(scores)) + " against " + loser + "."
        if sorted_p and sorted_p[0].mistakes:
            w = sorted_p[0]
            narrative += " " + w.player_name + "'s " + str(len(w.mistakes)) + " positioning errors were the biggest liability."
        sections = {}
        items = []
        for p in sorted_p[:3]:
            if p.mistakes:
                items.append(AgendaItem(
                    title=p.player_name + "'s free deaths cost rounds",
                    round_reference="Rounds " + ", ".join(str(m.round_number) for m in p.mistakes[:3]),
                    description="Team loses " + str(round(p.free_death_round_loss_correlation * 100)) + "% of rounds after " + p.player_name + "'s free deaths.",
                    data_points=["KAST: " + str(round(p.kast * 100, 1)) + "%", "K/D: " + str(p.kd_ratio)],
                    coaching_action="Run 1v1 trading drills with " + p.player_name + " for 15 min each scrim.",
                ))
        if items:
            sections["player_focus"] = items
        priorities = []
        if sorted_p and sorted_p[0].free_death_round_loss_correlation > 0.5:
            priorities.append("Trading drills for " + sorted_p[0].player_name)
        priorities.append("VOD review of key rounds")
        priorities.append("Economy coordination")
        return GameReviewAgenda(
            series_id=match_data.series_id,
            sections=sections or {"general": [AgendaItem(title="General review", round_reference="All", description="Review match", data_points=[])]},
            impactful_rounds=[1, 5, 13], match_narrative=narrative, practice_priorities=priorities[:3],
        )

    def _fallback_template_insights(self, profiles, strategy):
        insights = []
        for p in profiles:
            if p.free_death_round_loss_correlation > 0.6:
                insights.append(Insight(
                    title=p.player_name + ": Free deaths costing rounds",
                    description="Team loses " + str(round(p.free_death_round_loss_correlation * 100)) + "% of rounds when " + p.player_name + " dies without trading.",
                    evidence=["KAST: " + str(round(p.kast * 100, 1)) + "%"],
                    category=InsightCategory.PLAYER_IMPROVEMENT.value,
                    priority=Priority.HIGH.value,
                    coaching_action="1v1 trading drills with " + p.player_name + ", 15 min per scrim.",
                ))
        strat = strategy.to_dict() if hasattr(strategy, 'to_dict') else strategy
        wt = strat.get("win_type_distribution", {})
        if wt.get("opponentEliminated", 0) > 0.7:
            insights.append(Insight(
                title="Over-reliance on eliminations",
                description="Team wins through frags, not objectives. Risky against disciplined opponents.",
                evidence=["Elimination wins: " + str(round(wt["opponentEliminated"] * 100)) + "%"],
                category=InsightCategory.STRATEGY_ADJUSTMENT.value,
                priority=Priority.MEDIUM.value,
                coaching_action="Post-plant setups for 20 min. Spike execute drills on each site.",
            ))
        if not any(i.category == InsightCategory.PRIORITY_FOCUS.value for i in insights):
            insights.append(Insight(
                title="Economy discipline needed",
                description="Buy coordination gaps detected. Misbuys waste team economy.",
                evidence=["Check economy analysis for deviations"],
                category=InsightCategory.PRIORITY_FOCUS.value,
                priority=Priority.MEDIUM.value,
                coaching_action="Assign economy IGL. Review buy calls 10 min before each scrim.",
            ))
        return insights
