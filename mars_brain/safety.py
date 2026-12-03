"""Independent safety checks and emergency-stop handling."""

from __future__ import annotations

from .models import Position, RoverState, SensorReading
from .power import PowerSystem
from .terrain import TerrainMap

class SafetyViolation(RuntimeError):
    """A movement or state violates a safety invariant."""

class SafetyMonitor:
    def __init__(self, power: PowerSystem):
        self.power = power

    def evaluate(
        self,
        state: RoverState,
        terrain: TerrainMap,
        reading: SensorReading | None = None,
    ) -> list[str]:
        violations: list[str] = []
        if not terrain.in_bounds(state.position):
            violations.append("Rover position is outside terrain")
        elif not terrain.traversable(state.position):
            violations.append("Rover occupies a blocked cell")
        if state.battery <= self.power.critical:
            violations.append("Battery reached critical threshold")
        if reading is not None and not reading.valid:
            violations.append("Sensor reading is invalid")
        return violations

    def validate_move(
        self, current: Position, target: Position, terrain: TerrainMap
    ) -> None:
        if current.manhattan(target) != 1:
            raise SafetyViolation("Movement must be to an adjacent cell")
        if not terrain.in_bounds(target):
            raise SafetyViolation("Movement would leave terrain")
        if not terrain.traversable(target):
            raise SafetyViolation("Movement would enter a blocked cell")

    @staticmethod
    def engage(state: RoverState, reason: str) -> None:
        state.emergency_stop = True
        state.message = reason

    @staticmethod
    def reset(state: RoverState) -> None:
        state.emergency_stop = False
        state.message = "Emergency stop reset"
