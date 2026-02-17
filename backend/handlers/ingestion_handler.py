"""Lambda handler for data ingestion endpoints."""
import json
import os
import boto3
from ..services.ingestion import DataIngestionService

S3_BUCKET = os.environ.get("S3_BUCKET", "valorant-ai-coach-data")
GRID_API_KEY = os.environ.get("GRID_API_KEY", "")
s3 = boto3.client("s3")


def handler(event, context):
    """Route ingestion requests."""
    path = event.get("path", "")
    method = event.get("httpMethod", "GET")
    path_params = event.get("pathParameters") or {}

    try:
        svc = DataIngestionService(GRID_API_KEY)

        if path == "/api/tournaments" and method == "GET":
            tournaments = svc.fetch_tournaments()
            return _response(200, tournaments)

        if "/api/tournaments/" in path and path.endswith("/series") and method == "GET":
            tid = int(path_params.get("id", path.split("/")[3]))
            series = svc.fetch_tournament_series(tid)
            return _response(200, series)

        if "/api/series/" in path and path.endswith("/ingest") and method == "POST":
            sid = int(path_params.get("id", path.split("/")[3]))
            # Check S3 cache first
            cache_key = f"processed/{sid}/match_data.json"
            try:
                obj = s3.get_object(Bucket=S3_BUCKET, Key=cache_key)
                cached = json.loads(obj["Body"].read())
                return _response(200, {"status": "cached", "series_id": sid, "data": cached})
            except s3.exceptions.NoSuchKey:
                pass
            except Exception:
                pass

            match_data = svc.fetch_series_data(sid)
            data_dict = match_data.to_dict()

            # Cache to S3
            try:
                s3.put_object(Bucket=S3_BUCKET, Key=cache_key, Body=json.dumps(data_dict), ContentType="application/json")
            except Exception:
                pass

            return _response(200, {"status": "ingested", "series_id": sid, "data": data_dict})

        return _response(404, {"error": "Not found"})
    except Exception as e:
        return _response(500, {"error": str(e)})


def _response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*"},
        "body": json.dumps(body, default=str),
    }
