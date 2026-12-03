"""Dependency-free terminal telemetry dashboard."""

from __future__ import annotations

import os
import sys

from .models import Fault, Mission, RoverState, SensorReading, Task
from .terrain import TerrainMap

class TelemetryDashboard:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled and sys.stdout.isatty()

    @staticmethod
    def _battery_bar(percent: float, width: int = 24) -> str:
        filled = round(width * max(0.0, min(100.0, percent)) / 100)
        return "[" + "=" * filled + " " * (width - filled) + "]"

    def render(
        self,
        terrain: TerrainMap,
        state: RoverState,
        mission: Mission,
        task: Task | None,
        reading: SensorReading | None,
        path: list | None,
        fault: Fault | None,
    ) -> None:
        if not self.enabled:
            if state.tick % 10 == 0 or state.emergency_stop:
                print(
                    f"tick={state.tick:03d} mode={state.mode.value:<14} "
                    f"position=({state.position.x},{state.position.y}) "
                    f"battery={state.battery:5.1f}% message={state.message}"
                )
            return

        if os.name != "nt":
            print("\033[2J\033[H", end="")
        else:
            os.system("cls")

        task_text = (
            f"{task.kind.value} -> ({task.target.x},{task.target.y})"
            if task else "none"
        )
        fault_text = fault.message if fault else "none"
        path_set = set(path[1:]) if path else set()

        print("MARS-BRAIN v1.0 | AUTONOMOUS ROVER TELEMETRY")
        print("=" * 62)
        print(terrain.render(state.position, path_set))
        print("-" * 62)
        print(f"Mission:  {mission.mission_id} [{mission.status.value}]")
        print(f"Tick:     {state.tick:4d}       Mode: {state.mode.value}")
        print(
            f"Position: ({state.position.x:2d}, {state.position.y:2d})"
            f"       Distance: {state.distance}"
        )
        print(
            f"Battery:  {self._battery_bar(state.battery)} "
            f"{state.battery:5.1f}%"
        )
        print(f"Task:     {task_text}")
        print(f"Samples:  {state.samples}          Fault: {fault_text}")
        if reading:
            print(
                f"Sensors:  valid={reading.valid} cell={reading.cell.name} "
                f"resource={reading.resource_detected}"
            )
        print(f"Status:   {state.message}")
        print("Legend: @ rover  B base  R resource  # rock  ! hazard  * route")
