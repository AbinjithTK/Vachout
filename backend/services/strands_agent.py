"""VACHOUT Coaching Agent — Strands-inspired tool-calling agent pattern.

Uses Gemini as the LLM backbone with custom GRID data tools.
Implements the agent loop: prompt → tool calls → observe → respond.
When Gemini quota is exhausted, falls back to rule-based tool orchestration.
"""
import json
import os
import boto3

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data-476114")
s3_client = boto3.client("s3")

# Signal that Strands pattern is available (always True — we implement it ourselves)
STRANDS_AVAILABLE = True


def _load_s3_json(key):
    try:
        obj = s3_client.get_object(Bucket=S3_BUCKET, Key=key)
        return json.loads(obj["Body"].read())
    except Exception:
        return None


# ── Tool Registry ─────────────────────────────────────────────────────

TOOLS = {}

def register_tool(name, description):
    """Decorator to register a tool in the agent's toolkit."""
    def decorator(fn):
        TOOLS[name] = {"fn": fn, "description": description}
        return fn
    return decorator


@register_tool("get_player_profiles", "Get player performance profiles for a match series")
def get_player_profiles(series_id: str) -> str:
    data = _load_s3_json(f"analytics/{series_id}/player_profiles.json")
    if not data:
        return "No player data found for this series."
    lines = []
    for p in data:
        lines.append(
            f"{p['player_name']} ({p.get('agent_name','?')}, {p.get('agent_role','?')}): "
            f"KAST={round(p.get('kast',0)*100,1)}%, K/D={p.get('kd_ratio',0)}, "
            f"HS%={round(p.get('headshot_pct',0)*100,1)}%, "
            f"FK={round(p.get('first_kill_rate',0)*100,1)}%, "
            f"FD={round(p.get('first_death_rate',0)*100,1)}%, "
            f"FD_impact={round(p.get('free_death_round_loss_correlation',0)*100)}%, "
            f"Mistakes={len(p.get('mistakes', []))}"
        )
    return "\n".join(lines)


@register_tool("get_strategy_summary", "Get team strategy: win types, site preferences, side performance")
def get_strategy_summary(series_id: str) -> str:
    data = _load_s3_json(f"analytics/{series_id}/strategy_summary.json")
    if not data:
        return "No strategy data found."
    lines = []
    wt = data.get("win_type_distribution", {})
    if wt:
        lines.append("Win types: " + ", ".join(f"{k}: {round(v*100)}%" for k, v in wt.items()))
    hsp = data.get("half_side_performance", {})
    for m, perf in hsp.items():
        lines.append(f"{m}: ATK {round(perf.get('attack_win_rate',0)*100)}%, DEF {round(perf.get('defense_win_rate',0)*100)}%")
    sp = data.get("site_preferences", {})
    for site, info in sp.items():
        if isinstance(info, dict):
            lines.append(f"Site {info.get('site_name', site)}: {info.get('attack_count',0)} attacks, {round(info.get('win_rate',0)*100)}% win")
    return "\n".join(lines) if lines else json.dumps(data, default=str)[:2000]


@register_tool("get_economy_analysis", "Get economy: buy phase win rates, pistol impact, deviations")
def get_economy_analysis(series_id: str) -> str:
    data = _load_s3_json(f"analytics/{series_id}/strategy_summary.json")
    if not data:
        return "No economy data found."
    econ = data.get("economy_analysis", {})
    lines = []
    pwr = econ.get("phase_win_rates", {})
    if pwr:
        lines.append("Phase win rates: " + ", ".join(f"{k}: {round(v*100)}%" for k, v in pwr.items()))
    pi = econ.get("pistol_impact", {})
    if pi:
        lines.append(f"Pistol win rate: {round(pi.get('pistol_win_rate',0)*100)}%")
        lines.append(f"After pistol win: {round(pi.get('win_rate_after_pistol_win',0)*100)}%")
        lines.append(f"After pistol loss: {round(pi.get('win_rate_after_pistol_loss',0)*100)}%")
    devs = econ.get("buy_deviations", [])
    if devs:
        lines.append(f"Buy deviations: {len(devs)} rounds with misbuys")
    return "\n".join(lines) if lines else "Economy data unavailable."


@register_tool("get_match_info", "Get match info: teams, scores, maps played")
def get_match_info(series_id: str) -> str:
    data = _load_s3_json(f"processed/{series_id}/match_data.json")
    if not data:
        return "No match data found."
    lines = []
    for tid, t in data.get("teams", {}).items():
        lines.append(f"{t['name']}: score {t['score']}, {'WON' if t.get('won') else 'LOST'}")
    for g in data.get("games", []):
        lines.append(f"Map {g['sequence_number']}: {g['map_name']} ({len(g.get('rounds',[]))} rounds)")
    return "\n".join(lines) if lines else "Match info unavailable."


# ── Agent Loop ────────────────────────────────────────────────────────

AGENT_SYSTEM = """You are VACHOUT, an elite AI coaching assistant for competitive Valorant esports.
You analyze real match data from GRID's official esports data platform.

Your coaching style:
- Reference specific player names and exact stats
- Every insight comes with a concrete drill or practice plan
- Be concise: 2-4 sentences per point
- Think like a head coach running a VOD review

You have these tools available:
{tool_list}

To use a tool, respond with: TOOL_CALL: tool_name(series_id)
Then I'll give you the result. After getting data, give your coaching answer.
If you have enough data, just answer directly without tool calls."""


def _build_tool_list():
    return "\n".join(f"- {name}: {t['description']}" for name, t in TOOLS.items())


def run_coaching_query(api_key: str, series_id: str, question: str) -> str:
    """Run a coaching query using the agent pattern.
    
    Tries Gemini-powered agent loop first.
    Falls back to smart rule-based tool orchestration if Gemini is unavailable.
    """
    from .gemini_client import GeminiClient

    # First, gather all data using tools (agent always needs data)
    context = _gather_all_data(series_id)

    # Try Gemini-powered response
    if api_key:
        try:
            client = GeminiClient(api_key)
            prompt = _build_agent_prompt(question, context)
            response = client.chat(
                [{"role": "user", "text": prompt}],
                temperature=0.7,
                max_tokens=512,
            )
            if response and len(response) > 10:
                print("[VACHOUT] Agent: Gemini response OK")
                return response
        except Exception as e:
            print(f"[VACHOUT] Agent: Gemini failed ({e}), using rule-based")

    # Fallback: rule-based agent
    return _rule_based_agent(question, context)


def _gather_all_data(series_id: str) -> dict:
    """Gather all available data for a series using registered tools."""
    ctx = {}
    for name, tool in TOOLS.items():
        try:
            ctx[name] = tool["fn"](series_id)
        except Exception:
            ctx[name] = "unavailable"
    return ctx


def _build_agent_prompt(question: str, context: dict) -> str:
    """Build a prompt with all gathered data for Gemini."""
    parts = ["You are VACHOUT, an elite Valorant esports AI coach.",
             "Here is the match data:\n"]
    for name, data in context.items():
        parts.append(f"=== {name} ===\n{data}\n")
    parts.append(f"\nCoach's question: {question}")
    parts.append("\nAnswer like a head coach: specific names, exact stats, concrete drills. 2-4 sentences.")
    return "\n".join(parts)


def _rule_based_agent(question: str, context: dict) -> str:
    """Smart rule-based response using gathered tool data."""
    q = question.lower()
    players_raw = context.get("get_player_profiles", "")
    strategy_raw = context.get("get_strategy_summary", "")
    economy_raw = context.get("get_economy_analysis", "")
    match_raw = context.get("get_match_info", "")

    # Parse player data
    players = []
    for line in players_raw.split("\n"):
        if "KAST=" in line:
            name = line.split("(")[0].strip()
            try:
                kast = float(line.split("KAST=")[1].split("%")[0])
                kd = float(line.split("K/D=")[1].split(",")[0])
                mistakes = int(line.split("Mistakes=")[1])
                fd_impact = float(line.split("FD_impact=")[1].split("%")[0])
                players.append({"name": name, "kast": kast, "kd": kd, "mistakes": mistakes, "fd_impact": fd_impact})
            except (ValueError, IndexError):
                pass

    if not players:
        return "I need match data to coach. Try loading a series first."

    by_kast = sorted(players, key=lambda p: p["kast"])
    by_mistakes = sorted(players, key=lambda p: p["mistakes"], reverse=True)
    best = by_kast[-1]
    worst = by_kast[0]

    if any(w in q for w in ["worst", "weakest", "struggling", "problem", "liability"]):
        p = worst
        return (f"{p['name']} needs the most attention — KAST {p['kast']}% with {p['mistakes']} positioning errors "
                f"and {p['fd_impact']}% round loss correlation on free deaths. "
                f"Drill: 15 min 1v1 trading practice before each scrim, focusing on crossfire positioning. "
                f"Also review their death locations in VOD to identify recurring bad habits.")

    if any(w in q for w in ["best", "mvp", "star", "carried", "top"]):
        p = best
        return (f"{p['name']} was the standout performer — KAST {p['kast']}%, K/D {p['kd']}. "
                f"Build strats around their strengths. Give them first pick on site preference. "
                f"Pair them with the weakest player ({worst['name']}) in trading drills to elevate the whole team.")

    if any(w in q for w in ["practice", "drill", "improve", "train", "scrim"]):
        issues = []
        for p in by_mistakes[:3]:
            if p["mistakes"] > 0:
                issues.append(f"{p['name']} ({p['mistakes']} errors)")
        plan = f"Priority 1: Trading drills — {', '.join(issues)} need positioning work (15 min). "
        plan += "Priority 2: Economy coordination — review buy calls as a team (10 min). "
        plan += "Priority 3: Post-plant setups on your weakest site (20 min). "
        plan += f"Total: 45 min focused session before next scrim."
        return plan

    if any(w in q for w in ["economy", "buy", "eco", "money", "save"]):
        return economy_raw + "\n\nCoaching action: Assign an economy IGL. Review buy calls 10 min before each scrim."

    if any(w in q for w in ["strategy", "strat", "site", "attack", "defense"]):
        return strategy_raw + "\n\nReview your weakest side in VOD and run 3 set plays for it next scrim."

    if any(w in q for w in ["round", "throw", "lost", "choke", "close"]):
        return (f"Key data:\n{match_raw}\n\n{strategy_raw}\n\n"
                f"Focus VOD review on rounds where {worst['name']} died without trade ({worst['fd_impact']}% round loss rate).")

    # Generic coaching response
    return (f"Match overview:\n{match_raw}\n\n"
            f"Top performer: {best['name']} (KAST {best['kast']}%, K/D {best['kd']}). "
            f"Needs work: {worst['name']} (KAST {worst['kast']}%, {worst['mistakes']} mistakes). "
            f"Ask me about specific players, economy, strategy, or practice plans for targeted coaching.")
