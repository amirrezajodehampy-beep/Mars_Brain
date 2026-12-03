"""Battery and energy policy."""

from __future__ import annotations

from dataclasses import dataclass

@dataclass
class PowerSystem:
    capacity: float = 100.0
    reserve: float = 15.0
    critical: float = 5.0
    move_cost: float = 1.0
    hazard_surcharge: float = 1.5
    sensing_cost: float = 0.05
    collection_cost: float = 2.0
    charge_rate: float = 8.0

    def consume(self, battery: float, amount: float) -> float:
        if amount < 0:
            raise ValueError("Energy consumption cannot be negative")
        return max(0.0, battery - amount)

    def charge(self, battery: float) -> float:
        return min(self.capacity, battery + self.charge_rate)

    def route_energy(self, path_cost: float) -> float:
        return path_cost * self.move_cost

    def route_is_safe(
        self, battery: float, outbound_cost: float, return_cost: float = 0.0
    ) -> bool:
        required = self.route_energy(outbound_cost + return_cost) + self.reserve
        return battery >= required
