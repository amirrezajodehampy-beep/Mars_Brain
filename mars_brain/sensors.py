"""Deterministic simulated rover sensors."""

from __future__ import annotations

import random

from .models import Cell, Position, SensorReading
from .terrain import TerrainMap

class SensorSuite:
    def __init__(self, seed: int, noise_probability: float = 0.02):
        if not 0 <= noise_probability <= 1:
            raise ValueError("Noise probability must be between zero and one")
        self._rng = random.Random(seed + 10_007)
        self.noise_probability = noise_probability
        self.operational = True

    def scan(
        self,
        terrain: TerrainMap,
        position: Position,
        battery: float,
        tick: int,
    ) -> SensorReading:
        if not self.operational:
            return SensorReading(
                tick=tick,
                position=position,
                cell=terrain.cell(position),
                blocked={},
                resource_detected=False,
                battery_percent=battery,
                valid=False,
            )

        directions = {
            "north": Position(position.x, position.y - 1),
            "east": Position(position.x + 1, position.y),
            "south": Position(position.x, position.y + 1),
            "west": Position(position.x - 1, position.y),
        }
        blocked = {
            name: not terrain.traversable(pos)
            for name, pos in directions.items()
        }

        # Low-rate simulation noise flips one proximity result.
        if self._rng.random() < self.noise_probability:
            name = self._rng.choice(sorted(blocked))
            blocked[name] = not blocked[name]

        return SensorReading(
            tick=tick,
            position=position,
            cell=terrain.cell(position),
            blocked=blocked,
            resource_detected=terrain.cell(position) == Cell.RESOURCE,
            battery_percent=round(battery, 2),
            valid=True,
        )

    def reset(self) -> None:
        self.operational = True
