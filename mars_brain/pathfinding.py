"""A* path planning."""

from __future__ import annotations

import heapq
from itertools import count

from .models import Position
from .terrain import TerrainMap

class NoPathError(RuntimeError):
    """Raised when no traversable route exists."""

class AStarPlanner:
    def plan(
        self, terrain: TerrainMap, start: Position, goal: Position
    ) -> list[Position]:
        if not terrain.traversable(start):
            raise NoPathError(f"Start is not traversable: {start}")
        if not terrain.traversable(goal):
            raise NoPathError(f"Goal is not traversable: {goal}")
        if start == goal:
            return [start]

        sequence = count()
        frontier: list[tuple[float, int, Position]] = []
        heapq.heappush(frontier, (0.0, next(sequence), start))
        came_from: dict[Position, Position | None] = {start: None}
        cost_so_far: dict[Position, float] = {start: 0.0}

        while frontier:
            _, _, current = heapq.heappop(frontier)
            if current == goal:
                break

            for neighbour in terrain.neighbours(current):
                new_cost = cost_so_far[current] + terrain.movement_cost(neighbour)
                if neighbour not in cost_so_far or new_cost < cost_so_far[neighbour]:
                    cost_so_far[neighbour] = new_cost
                    priority = new_cost + neighbour.manhattan(goal)
                    heapq.heappush(
                        frontier, (priority, next(sequence), neighbour)
                    )
                    came_from[neighbour] = current

        if goal not in came_from:
            raise NoPathError(f"No path from {start} to {goal}")

        path: list[Position] = []
        current: Position | None = goal
        while current is not None:
            path.append(current)
            current = came_from[current]
        path.reverse()
        return path

    @staticmethod
    def path_cost(terrain: TerrainMap, path: list[Position]) -> float:
        return sum(terrain.movement_cost(pos) for pos in path[1:])
