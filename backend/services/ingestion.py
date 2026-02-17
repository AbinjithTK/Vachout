"""Data ingestion service - fetches and normalizes GRID data."""
import json
from ..models.data_models import (
    MatchData, GameRecord, RoundRecord, PlayerRoundStats,
    AGENT_ROLES, classify_economy_phase
)
from .grid_client import GridClient


class DataIngestionService:
    def __init__(self, api_key: str):
        self.client = GridClient(api_key)

    def fetch_tournaments(self):
        return self.client.fetch_tournaments()

    def fetch_tournament_series(self, tournament_id: int):
        return self.client.fetch_tournament_series(tournament_id)

    def fetch_series_data(self, series_id: int) -> MatchData:
        """Fetch full series data and normalize into MatchData."""
        state = self.client.fetch_series_state(series_id)
        match_data = self._normalize_series_state(state, series_id)

        # Try to fetch events JSONL for enrichment
        try:
            files = self.client.fetch_series_files(series_id)
            events_data = None
            for f in files if isinstance(files, list) else files.get("files", []):
                url = f.get("url", "") if isinstance(f, dict) else ""
                if "events" in url.lower() or f.get("type", "") == "events-grid":
                    events_data = self.client.download_file(url)
                    break
            if events_data:
                events_by_round = self._parse_events_jsonl(events_data)
                match_data = self._enrich_match_data(match_data, events_by_round)
        except Exception:
            pass  # Graceful degradation per Req 11.4

        return match_data

    def load_from_json(self, data: dict) -> MatchData:
        return MatchData.from_dict(data)


    def _normalize_series_state(self, state: dict, series_id: int) -> MatchData:
        """Convert raw GRID series state into MatchData."""
        teams = {}
        for t in state.get("teams", []):
            teams[str(t["id"])] = {"name": t.get("name", ""), "won": t.get("won", False), "score": t.get("score", 0)}

        # Build player-to-team mapping and game-level agent info from game teams
        player_team_map = {}  # player_id -> team_id
        player_agent_map = {}  # player_id -> {agent_name, money, loadout, networth, ...}

        games = []
        for game in state.get("games", []):
            game_teams = {}
            player_game_stats = {}
            for gt in game.get("teams", []):
                tid = str(gt["id"])
                game_teams[tid] = {
                    "name": gt.get("name", ""),
                    "side": gt.get("side", ""),
                    "won": gt.get("won", False),
                    "score": gt.get("score", 0),
                }
                for p in gt.get("players", []):
                    pid = str(p["id"])
                    player_team_map[pid] = tid
                    wk = self._weapon_kills_to_dict(p.get("weaponKills", []))
                    mk = self._multikills_to_dict(p.get("multikills", []))
                    agent_name = (p.get("character") or {}).get("name", "")
                    player_agent_map[pid] = {
                        "agent_name": agent_name,
                        "money": p.get("money", 0),
                        "loadout_value": p.get("loadoutValue", 0),
                        "net_worth": p.get("netWorth", 0),
                    }
                    player_game_stats[pid] = {
                        "multikills": mk,
                        "weapon_kills": wk,
                        "kills": p.get("kills", 0),
                        "deaths": p.get("deaths", 0),
                        "headshots": 0,
                        "agent_name": agent_name,
                        "abilities": [a.get("name", "") for a in p.get("abilities", [])],
                    }

            rounds = []
            for seg in game.get("segments", []):
                if seg.get("type") != "round":
                    continue
                rnd = self._normalize_round(seg, teams, player_agent_map)
                rounds.append(rnd)

            map_info = game.get("map") or {}
            games.append(GameRecord(
                game_id=str(game.get("id", "")),
                sequence_number=game.get("sequenceNumber", 0),
                map_name=map_info.get("name", "Unknown"),
                teams=game_teams,
                rounds=sorted(rounds, key=lambda r: r.sequence_number),
                player_game_stats=player_game_stats,
            ))

        return MatchData(
            series_id=str(series_id),
            started_at=state.get("started", ""),
            finished_at=state.get("finished", ""),
            teams=teams,
            games=sorted(games, key=lambda g: g.sequence_number),
        )

    @staticmethod
    def _weapon_kills_to_dict(wk_list):
        """Convert [{weaponName, count}, ...] to {weaponName: count}."""
        if isinstance(wk_list, dict):
            return wk_list
        result = {}
        for wk in (wk_list or []):
            if isinstance(wk, dict):
                name = wk.get("weaponName", "unknown")
                count = wk.get("count", 0) or 0
                result[name] = result.get(name, 0) + count
        return result

    @staticmethod
    def _multikills_to_dict(mk_list):
        """Convert [{numberOfKills, count}, ...] to {str(numberOfKills): count}."""
        if isinstance(mk_list, dict):
            return mk_list
        result = {}
        for mk in (mk_list or []):
            if isinstance(mk, dict):
                n = str(mk.get("numberOfKills", 0))
                result[n] = mk.get("count", 0)
        return result

    def _normalize_round(self, seg: dict, series_teams: dict, player_agent_map: dict = None) -> RoundRecord:
        """Normalize a single round segment."""
        side_map = {}
        winner_team_id = ""
        win_type = ""
        team_kills = {}
        team_deaths = {}
        team_loadout = {}
        team_money = {}
        team_net_worth = {}
        player_stats = []
        player_agent_map = player_agent_map or {}

        for st in seg.get("teams", []):
            tid = str(st["id"])
            side_map[tid] = st.get("side", "")
            if st.get("won"):
                winner_team_id = tid
                win_type = st.get("winType", "")
            team_kills[tid] = st.get("kills", 0)
            team_deaths[tid] = st.get("deaths", 0)

            players = st.get("players", [])
            total_loadout = 0
            total_money = 0
            total_nw = 0
            for p in players:
                pid = str(p["id"])
                # Get agent info from game-level data since segments don't have it
                agent_info = player_agent_map.get(pid, {})
                agent_name = agent_info.get("agent_name", "")
                agent_role = AGENT_ROLES.get(agent_name, "unknown")
                wk = self._weapon_kills_to_dict(p.get("weaponKills", []))
                kafp = p.get("killAssistsReceivedFromPlayer", [])
                if isinstance(kafp, list) and kafp and isinstance(kafp[0], dict):
                    kafp = [{"playerId": x.get("playerId", ""), "count": x.get("killAssistsReceived", 0)} for x in kafp]

                ps = PlayerRoundStats(
                    player_id=pid,
                    player_name=p.get("name", ""),
                    agent_name=agent_name,
                    agent_role=agent_role,
                    kills=p.get("kills", 0),
                    deaths=p.get("deaths", 0),
                    headshots=0,
                    alive=p.get("deaths", 0) == 0,
                    current_health=100 if p.get("deaths", 0) == 0 else 0,
                    current_armor=0,
                    money=agent_info.get("money", 0),
                    loadout_value=agent_info.get("loadout_value", 0),
                    net_worth=agent_info.get("net_worth", 0),
                    weapon_kills=wk,
                    kill_assists_given=p.get("killAssistsGiven", 0),
                    kill_assists_received=p.get("killAssistsReceived", 0),
                    kill_assists_received_from_player=kafp,
                )
                player_stats.append(ps)
                total_loadout += ps.loadout_value
                total_money += ps.money
                total_nw += ps.net_worth

            n = max(len(players), 1)
            team_loadout[tid] = total_loadout // n
            team_money[tid] = total_money
            team_net_worth[tid] = total_nw

        economy_phase = {tid: classify_economy_phase(lv) for tid, lv in team_loadout.items()}

        return RoundRecord(
            round_id=str(seg.get("id", "")),
            sequence_number=seg.get("sequenceNumber", 0),
            side=side_map,
            winner_team_id=winner_team_id,
            win_type=win_type,
            team_kills=team_kills,
            team_deaths=team_deaths,
            economy_phase=economy_phase,
            team_loadout=team_loadout,
            team_money=team_money,
            team_net_worth=team_net_worth,
            player_stats=player_stats,
        )


    def _parse_events_jsonl(self, events_data: list) -> dict:
        """Parse events JSONL into kill events and bomb plant events keyed by round/game."""
        events_by_game_round = {}  # (game_seq, round_seq) -> {kill_events, bomb_site}

        current_game = 0
        current_round = 0
        for event in events_data:
            etype = event.get("type", "")
            if etype == "game-started":
                current_game += 1
                current_round = 0
            elif etype == "round-started":
                current_round += 1
                key = (current_game, current_round)
                if key not in events_by_game_round:
                    events_by_game_round[key] = {"kill_events": [], "bomb_site": None}
            elif etype == "player-killed" or etype == "kill":
                key = (current_game, current_round)
                if key not in events_by_game_round:
                    events_by_game_round[key] = {"kill_events": [], "bomb_site": None}
                kill_event = {
                    "timestamp": event.get("occurredAt", event.get("timestamp", "")),
                    "killer_id": str(event.get("actor", {}).get("id", event.get("killerId", ""))),
                    "victim_id": str(event.get("target", {}).get("id", event.get("victimId", ""))),
                    "weapon": event.get("weapon", {}).get("name", event.get("weaponName", "")),
                }
                events_by_game_round[key]["kill_events"].append(kill_event)
            elif etype == "spike-planted" or etype == "bomb-planted":
                key = (current_game, current_round)
                if key not in events_by_game_round:
                    events_by_game_round[key] = {"kill_events": [], "bomb_site": None}
                site = event.get("site", event.get("bombSite", ""))
                if site:
                    events_by_game_round[key]["bomb_site"] = site

        return events_by_game_round

    def _enrich_match_data(self, match_data: MatchData, events_by_round: dict) -> MatchData:
        """Enrich MatchData with events JSONL data."""
        for game in match_data.games:
            for rnd in game.rounds:
                key = (game.sequence_number, rnd.sequence_number)
                if key in events_by_round:
                    rnd.kill_events = events_by_round[key].get("kill_events", [])
                    rnd.bomb_site = events_by_round[key].get("bomb_site")
        return match_data
