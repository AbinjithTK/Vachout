"""Main Lambda entry point - routes to appropriate handler."""
import json


def handler(event, context):
    """Route API Gateway events to the correct handler."""
    path = event.get("path", "")
    method = event.get("httpMethod", "GET")

    # Handle CORS preflight
    if method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            },
            "body": "",
        }

    try:
        if path.startswith("/api/tournaments"):
            from backend.handlers.ingestion_handler import handler as h
            return h(event, context)

        if "/ingest" in path:
            from backend.handlers.ingestion_handler import handler as h
            return h(event, context)

        if "/players" in path or "/strategy" in path or "/economy" in path:
            from backend.handlers.analytics_handler import handler as h
            return h(event, context)

        if "/review" in path or "/insights" in path:
            from backend.handlers.insights_handler import handler as h
            return h(event, context)

        if "/chat" in path:
            from backend.handlers.chat_handler import handler as h
            return h(event, context)

        if "/scenario" in path:
            from backend.handlers.scenario_handler import handler as h
            return h(event, context)

        return {
            "statusCode": 404,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": "Not found", "path": path}),
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)}),
        }
