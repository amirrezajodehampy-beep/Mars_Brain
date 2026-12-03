"""Mission creation and task sequencing."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from .models import (
    Mission,
    MissionStatus,
    Position,
    Task,
    TaskKind,
    TaskStatus,
)
from .pathfinding import AStarPlanner, NoPathError
from .terrain import TerrainMap

def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()

class MissionPlanner:
    def __init__(self, pathfinder: AStarPlanner):
        self.pathfinder = pathfinder

    def create_sample_mission(self, terrain: TerrainMap, seed: int) -> Mission:
        base = terrain.base
        candidates: list[tuple[float, Position]] = []
        for resource in terrain.resources():
            try:
                path = self.pathfinder.plan(terrain, base, resource)
                candidates.append((self.pathfinder.path_cost(terrain, path), resource))
            except NoPathError:
                continue
        if not candidates:
            raise NoPathError("No resource is reachable from base")

        _, target = min(candidates, key=lambda item: (item[0], item[1]))
        mission_id = f"MB-{uuid4().hex[:10].upper()}"
        return Mission(
            mission_id=mission_id,
            seed=seed,
            status=MissionStatus.PLANNED,
            started_at=utc_now(),
            tasks=[
                Task(TaskKind.NAVIGATE, target),
                Task(TaskKind.COLLECT, target),
                Task(TaskKind.RETURN, base),
                Task(TaskKind.RECHARGE, base),
            ],
        )

    @staticmethod
    def current_task(mission: Mission) -> Task | None:
        return next(
            (
                task for task in mission.tasks
                if task.status in {TaskStatus.PENDING, TaskStatus.ACTIVE}
            ),
            None,
        )

    @staticmethod
    def complete_task(task: Task) -> None:
        task.status = TaskStatus.COMPLETED

    @staticmethod
    def fail_task(task: Task) -> None:
        task.status = TaskStatus.FAILED
