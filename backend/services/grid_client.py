"""GRID Esports API client for Valorant data."""
import json
import httpx
import time
import io
import zipfile

CENTRAL_API = "https://api-op.grid.gg/central-data/graphql"
SERIES_STATE_API = "https://api-op.grid.gg/live-data-feed/series-state/graphql"
FILE_DOWNLOAD_API = "https://api.grid.gg/file-download"

VALORANT_TITLE_ID = 6
MAX_RETRIES = 3


class GridClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {"x-api-key": api_key, "Content-Type": "application/json"}

    def _request_with_retry(self, method, url, **kwargs):
        for attempt in range(MAX_RETRIES):
            try:
                with httpx.Client(timeout=30) as client:
                    resp = client.request(method, url, headers=self.headers, **kwargs)
                    resp.raise_for_status()
                    return resp
            except (httpx.HTTPError, httpx.TimeoutException) as e:
                if attempt == MAX_RETRIES - 1:
                    raise
                time.sleep(2 ** attempt)

    def _graphql(self, url, query, variables=None):
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        resp = self._request_with_retry("POST", url, json=payload)
        data = resp.json()
        if "errors" in data:
            raise Exception(f"GraphQL error: {data['errors']}")
        return data.get("data", {})


    def fetch_tournaments(self):
        """Fetch Valorant tournaments."""
        query = """
        query {
          tournaments(filter: {titleId: 6}) {
            edges {
              node {
                id
                name
                startDate
                endDate
              }
            }
          }
        }
        """
        data = self._graphql(CENTRAL_API, query)
        tournaments = []
        for edge in data.get("tournaments", {}).get("edges", []):
            node = edge["node"]
            tournaments.append({
                "id": int(node["id"]),
                "name": node.get("name", ""),
                "start_date": node.get("startDate", ""),
                "end_date": node.get("endDate", ""),
            })
        return tournaments

    def fetch_tournament_series(self, tournament_id: int):
        """Fetch all series for a tournament using allSeries query."""
        query = """
        query($tournamentId: ID!) {
          allSeries(filter: {tournamentId: $tournamentId}, first: 50) {
            edges {
              node {
                id
                startTimeScheduled
                teams {
                  baseInfo { id name }
                  scoreAdvantage
                }
              }
            }
          }
        }
        """
        data = self._graphql(CENTRAL_API, query, {"tournamentId": str(tournament_id)})
        series_list = []
        for edge in data.get("allSeries", {}).get("edges", []):
            node = edge["node"]
            teams = []
            for t in node.get("teams", []):
                base = t.get("baseInfo", {})
                teams.append({"id": str(base.get("id", "")), "name": base.get("name", ""), "score": 0, "won": False})
            series_list.append({
                "id": int(node["id"]),
                "start_time": node.get("startTimeScheduled", ""),
                "teams": teams,
                "tournament_name": "",
            })
        return series_list


    def fetch_series_state(self, series_id: int):
        """Fetch full post-match state from Series State API."""
        query = """
        query($seriesId: ID!) {
          seriesState(id: $seriesId) {
            id
            started
            finished
            teams {
              id
              name
              won
              score
            }
            games {
              id
              sequenceNumber
              map { name }
              teams {
                id
                name
                side
                won
                score
                players {
                  id
                  name
                  character { id name }
                  kills
                  deaths
                  money
                  loadoutValue
                  netWorth
                  weaponKills { weaponName count }
                  abilities { id name }
                  multikills { numberOfKills count }
                  killAssistsGiven
                  killAssistsReceived
                  killAssistsReceivedFromPlayer { playerId killAssistsReceived }
                  position { x y }
                }
              }
              segments {
                id
                type
                sequenceNumber
                teams {
                  id
                  name
                  side
                  won
                  kills
                  deaths
                  weaponKills { weaponName count }
                  players {
                    id
                    name
                    kills
                    deaths
                    weaponKills { weaponName count }
                    killAssistsGiven
                    killAssistsReceived
                    killAssistsReceivedFromPlayer { playerId killAssistsReceived }
                  }
                }
              }
            }
          }
        }
        """
        data = self._graphql(SERIES_STATE_API, query, {"seriesId": str(series_id)})
        return data.get("seriesState", {})

    def fetch_series_files(self, series_id: int):
        """Fetch file list for a series from File Download API."""
        url = f"{FILE_DOWNLOAD_API}/list/series/{series_id}"
        resp = self._request_with_retry("GET", url)
        return resp.json()

    def download_file(self, file_url: str):
        """Download a file from GRID File Download API."""
        resp = self._request_with_retry("GET", file_url)
        content_type = resp.headers.get("content-type", "")
        if "zip" in content_type or file_url.endswith(".zip"):
            z = zipfile.ZipFile(io.BytesIO(resp.content))
            results = []
            for name in z.namelist():
                content = z.read(name).decode("utf-8")
                if name.endswith(".jsonl"):
                    results.extend([json.loads(line) for line in content.strip().split("\n") if line.strip()])
                else:
                    results.append(json.loads(content))
            return results
        return resp.json()
