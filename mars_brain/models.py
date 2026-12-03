"""Shared domain models."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

class Cell(str, Enum):
    CLEAR = "."
    ROCK = "#"
    HAZARD = "!"
    RESOURCE = "R"
    BASE = "B"

class TaskKind(str, Enum):
    NAVIGATE = "navigate"
    COLLECT = "collect"
    RETURN = "return"
    RECHARGE = "recharge"

class TaskStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    FAILED = "failed"

class MissionStatus(str, Enum):
    PLANNED = "planned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"

class RoverMode(str, Enum):
    IDLE = "idle"
    SENSING = "sensing"
    PLANNING = "planning"
    MOVING = "moving"
    COLLECTING = "collecting"
    CHARGING = "charging"
    RECOVERING = "recovering"
    EMERGENCY_STOP = "emergency_stop"
    COMPLETE = "complete"

class FaultKind(str, Enum):
    SENSOR = "sensor"
    MOTOR = "motor"
    POWER = "power"
    NAVIGATION = "navigation"

@dataclass(frozen=True, order=True)
class Position:
    x: int
    y: int

    def manhattan(self, other: "Position") -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)

@dataclass
class SensorReading:
    tick: int
    position: Position
    cell: Cell
    blocked: dict[str, bool]
    resource_detected: bool
    battery_percent: float
    valid: bool = True

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["position"] = asdict(self.position)
        data["cell"] = self.cell.value
        return data

@dataclass
class Task:
    kind: TaskKind
    target: Position
    status: TaskStatus = TaskStatus.PENDING
    attempts: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "target": asdict(self.target),
            "status": self.status.value,
            "attempts": self.attempts,
        }

@dataclass
class Fault:
    kind: FaultKind
    message: str
    recoverable: bool = True
    attempts: int = 0
    active: bool = True

@dataclass
class Mission:
    mission_id: str
    seed: int
    tasks: list[Task]
    status: MissionStatus = MissionStatus.PLANNED
    ticks: int = 0
    samples_collected: int = 0
    reason: str = ""
    started_at: str = ""
    ended_at: str = ""
    events: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "mission_id": self.mission_id,
            "seed": self.seed,
            "status": self.status.value,
            "ticks": self.ticks,
            "samples_collected": self.samples_collected,
            "reason": self.reason,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "tasks": [task.to_dict() for task in self.tasks],
            "events": list(self.events),
        }

@dataclass
class RoverState:
    position: Position
    battery: float = 100.0
    mode: RoverMode = RoverMode.IDLE
    emergency_stop: bool = False
    samples: int = 0
    distance: int = 0
    tick: int = 0
    message: str = "Initialised"
