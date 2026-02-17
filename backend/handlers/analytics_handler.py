"""Lambda handler for analytics endpoints."""
import json
import os
import boto3
from ..models.data_models import MatchData
from ..services.micro_analytics import MicroAnalyticsEngine
from ..services.macro_analytics import MacroAnalyticsEngine

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data")
s3 = boto3.client("s3")


def handler(event, context):
    """Route analytics requests."""
    path = event.get("path", "")
    method = event.get("httpMethod", "GET")
    path_params = event.get("pathParameters") or {}

    try:
        sid = path_params.get("id", path.split("/")[3]) if "/api/series/" in path else None
        if not sid:
            return _response(400, {"error": "Missing series ID"})

        match_data = _load_match_data(sid)
        if not match_data:
            return _response(404, {"error": f"Series {sid} not ingested. Call POST /api/series/{sid}/ingest first."})

        team_id = event.get("queryStringParameters", {}).get("team_id") if event.get("queryStringParameters") else None

        if "/players" in path and method == "GET":
            # Check cache
            profiles = _load_cached(f"analytics/{sid}/player_profiles.json")
            if not profiles:
                engine = MicroAnalyticsEngine()
                profile_objs = engine.analyze(match_data, team_id)
                profiles = [p.to_dict() for p in profile_objs]
                _save_cached(f"analytics/{sid}/player_profiles.json", profiles)

            # Single player
            if "/players/" in path:
                pid = path_params.get("pid", path.split("/")[-1])
                player = next((p for p in profiles if str(p["player_id"]) == str(pid)), None)
                return _response(200, player) if player else _response(404, {"error": "Player not found"})

            return _response(200, profiles)

        if "/strategy" in path and method == "GET":
            cached = _load_cached(f"analytics/{sid}/strategy_summary.json")
            if not cached:
                engine = MacroAnalyticsEngine()
                summary = engine.analyze(match_data, team_id)
                cached = summary.to_dict()
                _save_cached(f"analytics/{sid}/strategy_summary.json", cached)
            return _response(200, cached)

        if "/economy" in path and method == "GET":
            cached = _load_cached(f"analytics/{sid}/economy_analysis.json")
            if not cached:
                engine = MacroAnalyticsEngine()
                summary = engine.analyze(match_data, team_id)
                cached = summary.economy_analysis.to_dict()
                _save_cached(f"analytics/{sid}/economy_analysis.json", cached)
            return _response(200, cached)

        return _response(404, {"error": "Not found"})
    except Exception as e:
        return _response(500, {"error": str(e)})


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
