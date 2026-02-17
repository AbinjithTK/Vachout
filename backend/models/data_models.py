"""Core data models for Valorant AI Coach."""
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional


class EconomyPhase(Enum):
    PISTOL = "pistol"
    ECO = "eco"
    HALF_BUY = "half_buy"
    FORCE_BUY = "force_buy"
    FULL_BUY = "full_buy"


class WinType(Enum):
    BOMB_EXPLODED = "bombExploded"
    BOMB_DEFUSED = "bombDefused"
    OPPONENT_ELIMINATED = "opponentEliminated"
    TIME_EXPIRED = "timeExpired"


class Side(Enum):
    ATTACK = "attack"
    DEFENSE = "defense"


class MistakeType(Enum):
    FREE_DEATH = "free_death"
    ECONOMY_MISMANAGEMENT = "economy_mismanagement"


class InsightCategory(Enum):
    PLAYER_IMPROVEMENT = "player_improvement"
    STRATEGY_ADJUSTMENT = "strategy_adjustment"
    PRIORITY_FOCUS = "priority_focus"


class Priority(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"



@dataclass
class PlayerRoundStats:
    player_id: str
    player_name: str
    agent_name: str
    agent_role: str
    kills: int = 0
    deaths: int = 0
    headshots: int = 0
    alive: bool = True
    current_health: int = 100
    current_armor: int = 0
    money: int = 0
    loadout_value: int = 0
    net_worth: int = 0
    weapon_kills: dict = field(default_factory=dict)
    kill_assists_given: int = 0
    kill_assists_received: int = 0
    kill_assists_received_from_player: list = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class RoundRecord:
    round_id: str
    sequence_number: int
    side: dict = field(default_factory=dict)
    winner_team_id: str = ""
    win_type: str = ""
    team_kills: dict = field(default_factory=dict)
    team_deaths: dict = field(default_factory=dict)
    economy_phase: dict = field(default_factory=dict)
    team_loadout: dict = field(default_factory=dict)
    team_money: dict = field(default_factory=dict)
    team_net_worth: dict = field(default_factory=dict)
    player_stats: list = field(default_factory=list)
    bomb_site: Optional[str] = None
    kill_events: list = field(default_factory=list)

    def to_dict(self):
        d = asdict(self)
        d["player_stats"] = [p.to_dict() if isinstance(p, PlayerRoundStats) else p for p in self.player_stats]
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "player_stats" in data:
            data["player_stats"] = [PlayerRoundStats.from_dict(p) if isinstance(p, dict) else p for p in data["player_stats"]]
        return cls(**data)


@dataclass
class GameRecord:
    game_id: str
    sequence_number: int
    map_name: str
    teams: dict = field(default_factory=dict)
    rounds: list = field(default_factory=list)
    player_game_stats: dict = field(default_factory=dict)  # player_id -> {multikills, weapon_kills, ...}

    def to_dict(self):
        d = asdict(self)
        d["rounds"] = [r.to_dict() if isinstance(r, RoundRecord) else r for r in self.rounds]
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "rounds" in data:
            data["rounds"] = [RoundRecord.from_dict(r) if isinstance(r, dict) else r for r in data["rounds"]]
        return cls(**data)


@dataclass
class MatchData:
    series_id: str
    started_at: str = ""
    finished_at: str = ""
    teams: dict = field(default_factory=dict)
    games: list = field(default_factory=list)

    def to_dict(self):
        d = {"series_id": self.series_id, "started_at": self.started_at,
             "finished_at": self.finished_at, "teams": self.teams}
        d["games"] = [g.to_dict() if isinstance(g, GameRecord) else g for g in self.games]
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "games" in data:
            data["games"] = [GameRecord.from_dict(g) if isinstance(g, dict) else g for g in data["games"]]
        return cls(**data)


@dataclass
class Mistake:
    round_id: str
    round_number: int
    player_id: str
    player_name: str
    mistake_type: str
    context: str

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class PlayerProfile:
    player_id: str
    player_name: str
    agent_name: str = ""
    agent_role: str = ""
    kast: float = 0.0
    kd_ratio: float = 0.0
    headshot_pct: float = 0.0
    first_kill_rate: float = 0.0
    first_death_rate: float = 0.0
    clutch_success_rate: float = 0.0
    weapon_profile: dict = field(default_factory=dict)
    operator_dependency: float = 0.0
    multikills: dict = field(default_factory=dict)
    mistakes: list = field(default_factory=list)
    mistake_frequencies: dict = field(default_factory=dict)
    is_outlier: dict = field(default_factory=dict)
    free_death_round_loss_correlation: float = 0.0
    total_kills: int = 0
    total_deaths: int = 0
    total_rounds: int = 0

    def to_dict(self):
        d = asdict(self)
        d["mistakes"] = [m.to_dict() if isinstance(m, Mistake) else m for m in self.mistakes]
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "mistakes" in data:
            data["mistakes"] = [Mistake.from_dict(m) if isinstance(m, dict) else m for m in data["mistakes"]]
        return cls(**data)


@dataclass
class SiteStats:
    site_name: str
    attack_count: int = 0
    win_count: int = 0
    win_rate: float = 0.0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class CompositionStats:
    map_name: str
    agents: list = field(default_factory=list)
    games_played: int = 0
    win_rate: float = 0.0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class PistolImpact:
    pistol_win_rate: float = 0.0
    win_rate_after_pistol_win: float = 0.0
    win_rate_after_pistol_loss: float = 0.0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class EconomyAnalysis:
    phase_win_rates: dict = field(default_factory=dict)
    buy_deviations: list = field(default_factory=list)
    pistol_impact: PistolImpact = field(default_factory=PistolImpact)
    money_trend: list = field(default_factory=list)
    weapon_economy_efficiency: dict = field(default_factory=dict)

    def to_dict(self):
        d = asdict(self)
        d["pistol_impact"] = self.pistol_impact.to_dict()
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "pistol_impact" in data and isinstance(data["pistol_impact"], dict):
            data["pistol_impact"] = PistolImpact.from_dict(data["pistol_impact"])
        return cls(**data)


@dataclass
class TeamStrategySummary:
    round_type_win_rates: dict = field(default_factory=dict)
    site_preferences: dict = field(default_factory=dict)
    agent_compositions: list = field(default_factory=list)
    economy_analysis: EconomyAnalysis = field(default_factory=EconomyAnalysis)
    per_map_breakdown: dict = field(default_factory=dict)
    half_side_performance: dict = field(default_factory=dict)
    win_type_distribution: dict = field(default_factory=dict)

    def to_dict(self):
        d = {
            "round_type_win_rates": self.round_type_win_rates,
            "site_preferences": {k: v.to_dict() if isinstance(v, SiteStats) else v for k, v in self.site_preferences.items()},
            "agent_compositions": [c.to_dict() if isinstance(c, CompositionStats) else c for c in self.agent_compositions],
            "economy_analysis": self.economy_analysis.to_dict() if isinstance(self.economy_analysis, EconomyAnalysis) else self.economy_analysis,
            "per_map_breakdown": self.per_map_breakdown,
            "half_side_performance": self.half_side_performance,
            "win_type_distribution": self.win_type_distribution,
        }
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "economy_analysis" in data and isinstance(data["economy_analysis"], dict):
            data["economy_analysis"] = EconomyAnalysis.from_dict(data["economy_analysis"])
        if "site_preferences" in data:
            data["site_preferences"] = {k: SiteStats.from_dict(v) if isinstance(v, dict) else v for k, v in data["site_preferences"].items()}
        if "agent_compositions" in data:
            data["agent_compositions"] = [CompositionStats.from_dict(c) if isinstance(c, dict) else c for c in data["agent_compositions"]]
        return cls(**data)


@dataclass
class AgendaItem:
    title: str
    round_reference: str
    description: str
    data_points: list = field(default_factory=list)
    coaching_action: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class GameReviewAgenda:
    series_id: str
    sections: dict = field(default_factory=dict)
    impactful_rounds: list = field(default_factory=list)
    match_narrative: str = ""
    practice_priorities: list = field(default_factory=list)

    def to_dict(self):
        d = {"series_id": self.series_id, "impactful_rounds": self.impactful_rounds,
             "match_narrative": self.match_narrative, "practice_priorities": self.practice_priorities}
        d["sections"] = {k: [i.to_dict() if isinstance(i, AgendaItem) else i for i in v] for k, v in self.sections.items()}
        return d

    @classmethod
    def from_dict(cls, d):
        data = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        if "sections" in data:
            data["sections"] = {k: [AgendaItem.from_dict(i) if isinstance(i, dict) else i for i in v] for k, v in data["sections"].items()}
        return cls(**data)


@dataclass
class Insight:
    title: str
    description: str
    evidence: list = field(default_factory=list)
    category: str = ""
    priority: str = ""
    coaching_action: str = ""

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class ScenarioInput:
    round_number: int
    player_count_team: int
    player_count_opponent: int
    economy_phase: str
    side: str
    alternative_action: str

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class ScenarioResult:
    estimated_win_probability: float = 0.5
    actual_outcome: str = ""
    sample_size: int = 0
    confidence: str = "low"
    similar_round_outcomes: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


# Agent role mapping
AGENT_ROLES = {
    "Jett": "duelist", "Raze": "duelist", "Reyna": "duelist", "Phoenix": "duelist",
    "Yoru": "duelist", "Neon": "duelist", "Iso": "duelist",
    "Brimstone": "controller", "Omen": "controller", "Viper": "controller",
    "Astra": "controller", "Harbor": "controller", "Clove": "controller",
    "Sova": "initiator", "Breach": "initiator", "Skye": "initiator",
    "KAY/O": "initiator", "Fade": "initiator", "Gekko": "initiator",
    "Killjoy": "sentinel", "Cypher": "sentinel", "Sage": "sentinel",
    "Chamber": "sentinel", "Deadlock": "sentinel", "Vyse": "sentinel",
}


def classify_economy_phase(avg_loadout: int) -> str:
    """Classify economy phase from team average loadout value."""
    if avg_loadout < 1000:
        return EconomyPhase.PISTOL.value
    elif avg_loadout < 2000:
        return EconomyPhase.ECO.value
    elif avg_loadout < 3500:
        return EconomyPhase.HALF_BUY.value
    elif avg_loadout < 4500:
        return EconomyPhase.FORCE_BUY.value
    else:
        return EconomyPhase.FULL_BUY.value
