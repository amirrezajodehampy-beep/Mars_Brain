"""Autonomous mission execution controller."""

from __future__ import annotations

import logging
import time

from .dashboard import TelemetryDashboard
from .faults import FaultManager
from .memory import MissionStore
from .mission import MissionPlanner, utc_now
from .models import (
    Cell,
    FaultKind,
    Mission,
    MissionStatus,
    RoverMode,
    RoverState,
    Task,
    TaskKind,
    TaskStatus,
)
from .pathfinding import AStarPlanner, NoPathError
from .power import PowerSystem
from .safety import SafetyMonitor, SafetyViolation
from .sensors import SensorSuite
from .terrain import TerrainMap

class RoverController:
    def __init__(
        self,
        terrain: TerrainMap,
        mission: Mission,
        store: MissionStore,
        logger: logging.Logger,
        dashboard: TelemetryDashboard,
        seed: int,
        tick_delay: float = 0.08,
    ):
        self.terrain = terrain
        self.mission = mission
        self.store = store
        self.logger = logger
        self.dashboard = dashboard
        self.tick_delay = max(0.0, tick_delay)
        self.pathfinder = AStarPlanner()
        self.planner = MissionPlanner(self.pathfinder)
        self.power = PowerSystem()
        self.safety = SafetyMonitor(self.power)
        self.sensors = SensorSuite(seed)
        self.faults = FaultManager(seed)
        self.state = RoverState(position=terrain.base)
        self.path: list = []
        self.reading = None
        self._saved = False

    def _log(self, level: int, message: str, **data: object) -> None:
        data.update(
            tick=self.state.tick,
            mission_id=self.mission.mission_id,
            battery=round(self.state.battery, 2),
            position={
                "x": self.state.position.x,
                "y": self.state.position.y,
            },
        )
        self.logger.log(level, message, extra={"event_data": data})

    def _abort(self, reason: str, failed: bool = True) -> None:
        self.safety.engage(self.state, reason)
        self.state.mode = RoverMode.EMERGENCY_STOP
        self.mission.status = (
            MissionStatus.FAILED if failed else MissionStatus.ABORTED
        )
        self.mission.reason = reason
        self.mission.events.append(f"Emergency stop: {reason}")
        self._log(logging.ERROR, "mission_stopped", reason=reason)

    def _plan_path(self, task: Task) -> bool:
        self.state.mode = RoverMode.PLANNING
        try:
            path = self.pathfinder.plan(
                self.terrain, self.state.position, task.target
            )
            outbound = self.pathfinder.path_cost(self.terrain, path)
            return_cost = 0.0
            if task.kind == TaskKind.NAVIGATE:
                return_path = self.pathfinder.plan(
                    self.terrain, task.target, self.terrain.base
                )
                return_cost = self.pathfinder.path_cost(
                    self.terrain, return_path
                )

            if not self.power.route_is_safe(
                self.state.battery, outbound, return_cost
            ):
                self._abort("Insufficient energy for route and reserve")
                return False

            self.path = path
            self.state.message = f"Route planned: {len(path) - 1} moves"
            self._log(
                logging.INFO,
                "route_planned",
                task=task.kind.value,
                steps=len(path) - 1,
                cost=outbound,
            )
            return True
        except NoPathError as exc:
            task.status = TaskStatus.FAILED
            self._abort(str(exc))
            return False

    def _move_one_step(self, task: Task) -> None:
        if not self.path or self.path[0] != self.state.position:
            if not self._plan_path(task):
                return

        if len(self.path) == 1:
            task.status = TaskStatus.COMPLETED
            self.path = []
            self.state.message = f"Reached target for {task.kind.value}"
            return

        target = self.path[1]
        try:
            self.safety.validate_move(
                self.state.position, target, self.terrain
            )
        except SafetyViolation as exc:
            self._abort(str(exc))
            return

        if self.faults.active and self.faults.active.kind == FaultKind.MOTOR:
            self.state.message = "Movement blocked by motor fault"
            return

        cost = self.power.move_cost
        if self.terrain.cell(target) == Cell.HAZARD:
            cost += self.power.hazard_surcharge
        if self.state.battery - cost <= self.power.critical:
            self._abort("Move would violate critical battery threshold")
            return

        self.state.battery = self.power.consume(self.state.battery, cost)
        self.state.position = target
        self.state.distance += 1
        self.state.mode = RoverMode.MOVING
        self.path.pop(0)
        self.state.message = f"Moved to ({target.x}, {target.y})"
        self._log(logging.INFO, "rover_moved", move_cost=cost)

        if self.state.position == task.target:
            task.status = TaskStatus.COMPLETED
            self.path = []
            self.state.message = f"Completed {task.kind.value}"

    def _collect(self, task: Task) -> None:
        if self.state.position != task.target:
            self._abort("Collection attempted away from target")
            return
        self.state.mode = RoverMode.COLLECTING
        if self.state.battery <= self.power.collection_cost + self.power.critical:
            self._abort("Insufficient energy to collect sample")
            return
        if not self.terrain.collect(self.state.position):
            self._abort("Resource no longer present at collection target")
            return

        self.state.battery = self.power.consume(
            self.state.battery, self.power.collection_cost
        )
        self.state.samples += 1
        self.mission.samples_collected += 1
        task.status = TaskStatus.COMPLETED
        self.state.message = "Resource sample secured"
        self._log(logging.INFO, "sample_collected")

    def _recharge(self, task: Task) -> None:
        if self.state.position != self.terrain.base:
            self._abort("Charging attempted away from base")
            return
        self.state.mode = RoverMode.CHARGING
        previous = self.state.battery
        self.state.battery = self.power.charge(self.state.battery)
        self.state.message = (
            f"Solar charging: {previous:.1f}% -> {self.state.battery:.1f}%"
        )
        if self.state.battery >= self.power.capacity:
            task.status = TaskStatus.COMPLETED

    def _execute_task(self, task: Task) -> None:
        task.status = TaskStatus.ACTIVE
        if task.kind in {TaskKind.NAVIGATE, TaskKind.RETURN}:
            self._move_one_step(task)
        elif task.kind == TaskKind.COLLECT:
            self._collect(task)
        elif task.kind == TaskKind.RECHARGE:
            self._recharge(task)
        else:
            self._abort(f"Unsupported task: {task.kind}")

    def _recover_fault(self) -> bool:
        fault = self.faults.active
        if fault is None:
            return True

        self.state.mode = RoverMode.RECOVERING
        self.state.message = f"Recovering: {fault.message}"
        self._log(
            logging.WARNING,
            "fault_recovery_attempt",
            fault=fault.kind.value,
            attempt=fault.attempts + 1,
        )
        if fault.kind == FaultKind.SENSOR:
            self.sensors.operational = False

        if self.faults.recover(self.sensors):
            self.state.message = f"Recovered from {fault.kind.value} fault"
            self.mission.events.append(self.state.message)
            self._log(
                logging.INFO, "fault_recovered", fault=fault.kind.value
            )
            self.path = []
            return True

        if not fault.recoverable or fault.attempts >= self.faults.max_recovery_attempts:
            self._abort(f"Unrecoverable fault: {fault.message}")
        return False

    def _finalise(self) -> None:
        if self._saved:
            return
        self.mission.ticks = self.state.tick
        self.mission.ended_at = utc_now()
        self.store.save(self.mission)
        self._saved = True
        self._log(
            logging.INFO,
            "mission_finalised",
            status=self.mission.status.value,
            samples=self.mission.samples_collected,
        )

    def run(
        self,
        max_ticks: int = 300,
        injected_fault: FaultKind | None = None,
        fault_tick: int = 10,
    ) -> Mission:
        if max_ticks < 1:
            raise ValueError("max_ticks must be positive")

        self.mission.status = MissionStatus.RUNNING
        self._log(logging.INFO, "mission_started", seed=self.mission.seed)

        try:
            while self.state.tick < max_ticks:
                self.state.tick += 1
                self.mission.ticks = self.state.tick

                if (
                    injected_fault
                    and self.state.tick == fault_tick
                    and self.faults.active is None
                ):
                    fault = self.faults.inject(injected_fault)
                    self.mission.events.append(
                        f"Injected {fault.kind.value} fault at tick "
                        f"{self.state.tick}"
                    )
                    self._log(
                        logging.WARNING,
                        "fault_injected",
                        fault=fault.kind.value,
                    )

                if self.faults.active and not self._recover_fault():
                    self.dashboard.render(
                        self.terrain,
                        self.state,
                        self.mission,
                        self.planner.current_task(self.mission),
                        self.reading,
                        self.path,
                        self.faults.active,
                    )
                    if self.state.emergency_stop:
                        break
                    continue

                self.state.mode = RoverMode.SENSING
                self.state.battery = self.power.consume(
                    self.state.battery, self.power.sensing_cost
                )
                self.reading = self.sensors.scan(
                    self.terrain,
                    self.state.position,
                    self.state.battery,
                    self.state.tick,
                )

                violations = self.safety.evaluate(
                    self.state, self.terrain, self.reading
                )
                if violations:
                    self._abort("; ".join(violations))
                    self.dashboard.render(
                        self.terrain,
                        self.state,
                        self.mission,
                        self.planner.current_task(self.mission),
                        self.reading,
                        self.path,
                        self.faults.active,
                    )
                    break

                task = self.planner.current_task(self.mission)
                if task is None:
                    self.mission.status = MissionStatus.COMPLETED
                    self.mission.reason = "All mission tasks completed"
                    self.state.mode = RoverMode.COMPLETE
                    self.state.message = self.mission.reason
                    break

                self._execute_task(task)
                self.dashboard.render(
                    self.terrain,
                    self.state,
                    self.mission,
                    task,
                    self.reading,
                    self.path,
                    self.faults.active,
                )

                if self.state.emergency_stop:
                    break
                if self.tick_delay:
                    time.sleep(self.tick_delay)

            if self.mission.status == MissionStatus.RUNNING:
                self._abort(
                    f"Mission exceeded maximum duration of {max_ticks} ticks"
                )
        except KeyboardInterrupt:
            self._abort("Operator interrupted mission", failed=False)
        except Exception as exc:
            self._abort(f"Unhandled controller error: {exc}")
            self.logger.exception("controller_exception")
        finally:
            self._finalise()
            task = self.planner.current_task(self.mission)
            self.dashboard.render(
                self.terrain,
                self.state,
                self.mission,
                task,
                self.reading,
                self.path,
                self.faults.active,
            )

        return self.mission
