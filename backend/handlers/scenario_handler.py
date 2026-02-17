"""Lambda handler for scenario modeling endpoint."""
import json
import os
import boto3
from ..models.data_models import MatchData, ScenarioInput
from ..services.scenario_modeler import ScenarioModeler

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data")
s3 = boto3.client("s3")


def handler(event, context):
    path = event.get("path", "")
    method = event.get("httpMethod", "POST")
    path_params = event.get("pathParameters") or {}

    try:
        sid = path_params.get("id", path.split("/")[3]) if "/api/series/" in path else None
        if not sid:
            return _response(400, {"error": "Missing series ID"})

        match_data = _load_match_data(sid)
        if not match_data:
            return _response(404, {"error": f"Series {sid} not ingested."})

        body = json.loads(event.get("body", "{}"))
        scenario = ScenarioInput.from_dict(body)

        all_rounds = [r for g in match_data.games for r in g.rounds]
        modeler = ScenarioModeler()
        result = modeler.estimate_outcome(scenario, all_rounds)

        return _response(200, result.to_dict())
    except Exception as e:
        return _response(500, {"error": str(e)})


def _load_match_data(sid):
    try:
        obj = s3.get_object(Bucket=S3_BUCKET, Key=f"processed/{sid}/match_data.json")
        return MatchData.from_dict(json.loads(obj["Body"].read()))
    except Exception:
        return None


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"},
        "body": json.dumps(body, default=str),
    }
