"""Lambda handler for AI coaching chat — Strands agent with Gemini fallback."""
import json
import os
import boto3
from ..services.insight_generator import InsightGenerator
from ..services.strands_agent import run_coaching_query, STRANDS_AVAILABLE

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
s3 = boto3.client("s3")


def handler(event, context):
    try:
        body = json.loads(event.get("body", "{}"))
        sid = str(body.get("series_id", ""))
        messages = body.get("messages", [])
        use_strands = body.get("use_strands", True)

        if not sid or not messages:
            return _response(400, {"error": "Need series_id and messages"})

        last_msg = messages[-1].get("text", "") if messages else ""
        engine_used = "fallback"

        # Try Strands agent first
        if use_strands and STRANDS_AVAILABLE and GEMINI_API_KEY:
            try:
                print("[VACHOUT] Using Strands agent for chat")
                reply = run_coaching_query(GEMINI_API_KEY, sid, last_msg)
                if reply and not reply.startswith("["):
                    engine_used = "strands"
                    return _response(200, {"reply": reply, "engine": engine_used})
                print(f"[VACHOUT] Strands returned: {reply[:100]}")
            except Exception as e:
                print(f"[VACHOUT] Strands failed: {e}")

        # Fallback to direct Gemini chat
        ctx = {}
        for key, label in [("player_profiles", "players"), ("strategy_summary", "strategy")]:
            try:
                obj = s3.get_object(Bucket=S3_BUCKET, Key=f"analytics/{sid}/{key}.json")
                ctx[label] = json.loads(obj["Body"].read())
            except Exception:
                pass

        if GEMINI_API_KEY:
            try:
                gen = InsightGenerator(GEMINI_API_KEY)
                reply = gen.generate_chat_response(messages, ctx)
                engine_used = "gemini"
                return _response(200, {"reply": reply, "engine": engine_used})
            except Exception as e:
                print(f"[VACHOUT] Gemini chat failed: {e}")

        # Final fallback — rule-based response
        reply = _rule_based_response(last_msg, ctx)
        return _response(200, {"reply": reply, "engine": "rule-based"})

    except Exception as e:
        return _response(500, {"error": str(e)})


def _rule_based_response(question: str, ctx: dict) -> str:
    """Generate a coaching response from data without AI."""
    q = question.lower()
    players = ctx.get("players", [])
    strategy = ctx.get("strategy", {})

    if not players:
        return "I don't have match data loaded yet. Try ingesting a series first."

    # Sort players by various metrics
    by_kast = sorted(players, key=lambda p: p.get("kast", 0))
    by_kd = sorted(players, key=lambda p: p.get("kd_ratio", 0))
    by_mistakes = sorted(players, key=lambda p: len(p.get("mistakes", [])), reverse=True)

    if any(w in q for w in ["worst", "weakest", "struggling", "problem"]):
        p = by_kast[0]
        return (f"{p['player_name']} had the toughest game — "
                f"KAST of {round(p['kast']*100,1)}% with {len(p.get('mistakes',[]))} positioning errors. "
                f"K/D was {p['kd_ratio']}. Focus trading drills with this player for 15 min next scrim.")

    if any(w in q for w in ["best", "mvp", "star", "carried"]):
        p = by_kast[-1]
        return (f"{p['player_name']} was the standout — "
                f"KAST of {round(p['kast']*100,1)}%, K/D {p['kd_ratio']}, "
                f"HS% {round(p['headshot_pct']*100,1)}%. Build strats around their strengths.")

    if any(w in q for w in ["practice", "drill", "improve", "train"]):
        top_issue = by_mistakes[0] if by_mistakes else None
        if top_issue and top_issue.get("mistakes"):
            return (f"Priority 1: Trading drills with {top_issue['player_name']} (15 min). "
                    f"Priority 2: Economy coordination review (10 min). "
                    f"Priority 3: Post-plant setups on weak sites (20 min).")
        return "Focus on: 1) Trading drills (15 min), 2) Economy calls (10 min), 3) Site executes (20 min)."

    if any(w in q for w in ["economy", "buy", "eco", "money"]):
        econ = strategy.get("economy_analysis", {})
        pi = econ.get("pistol_impact", {})
        if pi:
            return (f"Pistol win rate: {round(pi.get('pistol_win_rate',0)*100)}%. "
                    f"After pistol win: {round(pi.get('win_rate_after_pistol_win',0)*100)}% map win rate. "
                    f"After pistol loss: {round(pi.get('win_rate_after_pistol_loss',0)*100)}%. "
                    f"Economy discipline is key — assign an economy IGL.")
        return "Check the Economy tab for detailed buy phase analysis."

    if any(w in q for w in ["round", "throw", "lost", "choke"]):
        wt = strategy.get("win_type_distribution", {})
        if wt:
            return (f"Win type breakdown: {', '.join(f'{k}: {round(v*100)}%' for k,v in wt.items())}. "
                    f"Review the Game Review tab for round-by-round analysis of key moments.")
        return "Check the Game Review tab for round-by-round breakdown."

    # Generic response
    return (f"I've analyzed {len(players)} players in this series. "
            f"Top performer: {by_kast[-1]['player_name']} (KAST {round(by_kast[-1]['kast']*100,1)}%). "
            f"Needs work: {by_kast[0]['player_name']} (KAST {round(by_kast[0]['kast']*100,1)}%). "
            f"Ask me about specific players, economy, strategy, or practice plans.")


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*",
                    "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"},
        "body": json.dumps(body, default=str),
    }
