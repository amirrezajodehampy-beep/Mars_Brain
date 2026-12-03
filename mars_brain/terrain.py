"""Deterministic terrain generation and map operations."""

from __future__ import annotations

import random
from collections import deque

from .models import Cell, Position

class TerrainMap:
    """A bounded rectangular grid containing traversable and blocked cells."""

    def __init__(self, width: int, height: int, grid: list[list[Cell]]):
        if width < 5 or height < 5:
            raise ValueError("Terrain dimensions must both be at least 5")
        if len(grid) != height or any(len(row) != width for row in grid):
            raise ValueError("Grid dimensions do not match width and height")
        self.width = width
        self.height = height
        self.grid = grid

    @classmethod
    def generate(
        cls,
        width: int = 20,
        height: int = 12,
        seed: int = 42,
        obstacle_rate: float = 0.14,
        hazard_rate: float = 0.06,
        resources: int = 3,
    ) -> "TerrainMap":
        if not 0 <= obstacle_rate <= 0.4 or not 0 <= hazard_rate <= 0.3:
            raise ValueError("Terrain rates are outside supported ranges")
        if resources < 1:
            raise ValueError("At least one resource is required")

        rng = random.Random(seed)
        base = Position(0, 0)

        for _ in range(100):
            grid = [[Cell.CLEAR for _ in range(width)] for _ in range(height)]
            grid[base.y][base.x] = Cell.BASE

            for y in range(height):
                for x in range(width):
                    if Position(x, y) == base:
                        continue
                    roll = rng.random()
                    if roll < obstacle_rate:
                        grid[y][x] = Cell.ROCK
                    elif roll < obstacle_rate + hazard_rate:
                        grid[y][x] = Cell.HAZARD

            # Keep the immediate launch corridor usable.
            for pos in (Position(1, 0), Position(0, 1)):
                if pos.x < width and pos.y < height:
                    grid[pos.y][pos.x] = Cell.CLEAR

            terrain = cls(width, height, grid)
            reachable = [
                p for p in terrain.reachable_from(base)
                if p != base and p.manhattan(base) >= 4
            ]
            if len(reachable) < resources:
                continue
            rng.shuffle(reachable)
            for pos in reachable[:resources]:
                terrain.grid[pos.y][pos.x] = Cell.RESOURCE
            return terrain

        raise RuntimeError("Could not generate connected terrain after 100 attempts")

    @property
    def base(self) -> Position:
        for y, row in enumerate(self.grid):
            for x, cell in enumerate(row):
                if cell == Cell.BASE:
                    return Position(x, y)
        raise RuntimeError("Terrain has no base")

    def in_bounds(self, pos: Position) -> bool:
        return 0 <= pos.x < self.width and 0 <= pos.y < self.height

    def cell(self, pos: Position) -> Cell:
        if not self.in_bounds(pos):
            raise IndexError(f"Position outside terrain: {pos}")
        return self.grid[pos.y][pos.x]

    def traversable(self, pos: Position) -> bool:
        return self.in_bounds(pos) and self.cell(pos) != Cell.ROCK

    def movement_cost(self, pos: Position) -> float:
        if not self.traversable(pos):
            return float("inf")
        return 3.0 if self.cell(pos) == Cell.HAZARD else 1.0

    def neighbours(self, pos: Position) -> list[Position]:
        candidates = (
            Position(pos.x, pos.y - 1),
            Position(pos.x + 1, pos.y),
            Position(pos.x, pos.y + 1),
            Position(pos.x - 1, pos.y),
        )
        return [p for p in candidates if self.traversable(p)]

    def resources(self) -> list[Position]:
        return [
            Position(x, y)
            for y, row in enumerate(self.grid)
            for x, cell in enumerate(row)
            if cell == Cell.RESOURCE
        ]

    def collect(self, pos: Position) -> bool:
        if self.cell(pos) != Cell.RESOURCE:
            return False
        self.grid[pos.y][pos.x] = Cell.CLEAR
        return True

    def reachable_from(self, start: Position) -> set[Position]:
        if not self.traversable(start):
            return set()
        visited = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbour in self.neighbours(current):
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append(neighbour)
        return visited

    def render(self, rover: Position | None = None, path: set[Position] | None = None) -> str:
        path = path or set()
        lines: list[str] = []
        for y, row in enumerate(self.grid):
            rendered: list[str] = []
            for x, cell in enumerate(row):
                pos = Position(x, y)
                if rover == pos:
                    rendered.append("@")
                elif pos in path and cell == Cell.CLEAR:
                    rendered.append("*")
                else:
                    rendered.append(cell.value)
            lines.append(" ".join(rendered))
        return "\n".join(lines)
