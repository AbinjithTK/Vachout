"""Lambda handler for insights and game review endpoints."""
import json
import os
import boto3
from ..models.data_models import MatchData, PlayerProfile, TeamStrategySummary
from ..services.micro_analytics import MicroAnalyticsEngine
from ..services.macro_analytics import MacroAnalyticsEngine
from ..services.insight_generator import InsightGenerator

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
s3 = boto3.client("s3")


def handler(event, context):
    path = event.get("path", "")
    path_params = event.get("pathParameters") or {}

    try:
        sid = path_params.get("id", path.split("/")[3]) if "/api/series/" in path else None
        if not sid:
            return _response(400, {"error": "Missing series ID"})

        match_data = _load_match_data(sid)
        if not match_data:
            return _response(404, {"error": f"Series {sid} not ingested."})

        team_id = (event.get("queryStringParameters") or {}).get("team_id")

        # Load or compute analytics
        profiles = _load_or_compute_profiles(sid, match_data, team_id)
        strategy = _load_or_compute_strategy(sid, match_data, team_id)

        gen = InsightGenerator(GEMINI_API_KEY)

        if "/review" in path:
            cached = _load_cached(f"analytics/{sid}/game_review.json")
            if not cached:
                review = gen.generate_game_review(match_data, profiles, strategy)
                cached = review.to_dict()
                _save_cached(f"analytics/{sid}/game_review.json", cached)
            return _response(200, cached)

        if "/insights" in path:
            cached = _load_cached(f"analytics/{sid}/insights.json")
            if not cached:
                insights = gen.generate_insights(profiles, strategy)
                cached = [i.to_dict() for i in insights]
                _save_cached(f"analytics/{sid}/insights.json", cached)
            return _response(200, cached)

        return _response(404, {"error": "Not found"})
    except Exception as e:
        return _response(500, {"error": str(e)})


def _load_or_compute_profiles(sid, match_data, team_id):
    cached = _load_cached(f"analytics/{sid}/player_profiles.json")
    if cached:
        return [PlayerProfile.from_dict(p) for p in cached]
    engine = MicroAnalyticsEngine()
    profiles = engine.analyze(match_data, team_id)
    _save_cached(f"analytics/{sid}/player_profiles.json", [p.to_dict() for p in profiles])
    return profiles


def _load_or_compute_strategy(sid, match_data, team_id):
    cached = _load_cached(f"analytics/{sid}/strategy_summary.json")
    if cached:
        return TeamStrategySummary.from_dict(cached)
    engine = MacroAnalyticsEngine()
    summary = engine.analyze(match_data, team_id)
    _save_cached(f"analytics/{sid}/strategy_summary.json", summary.to_dict())
    return summary


def _load_match_data(sid):
    try:
        obj = s3.get_object(Bucket=S3_BUCKET, Key=f"processed/{sid}/match_data.json")
        return MatchData.from_dict(json.loads(obj["Body"].read()))
    except Exception:
        return None


def _load_cached(key):
    try:
        obj = s3.get_object(Bucket=S3_BUCKET, Key=key)
        return json.loads(obj["Body"].read())
    except Exception:
        return None


def _save_cached(key, data):
    try:
        s3.put_object(Bucket=S3_BUCKET, Key=key, Body=json.dumps(data, default=str), ContentType="application/json")
    except Exception:
        pass


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"},
        "body": json.dumps(body, default=str),
    }
