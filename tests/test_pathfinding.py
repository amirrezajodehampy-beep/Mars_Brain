import unittest

from mars_brain.models import Cell, Position
from mars_brain.pathfinding import AStarPlanner, NoPathError
from mars_brain.terrain import TerrainMap

class PathfindingTests(unittest.TestCase):
    def test_finds_path_around_rock(self):
        grid = [
            [Cell.BASE, Cell.ROCK, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.CLEAR, Cell.ROCK, Cell.CLEAR, Cell.ROCK, Cell.CLEAR],
            [Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.ROCK, Cell.CLEAR],
            [Cell.ROCK, Cell.ROCK, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.RESOURCE],
        ]
        terrain = TerrainMap(5, 5, grid)
        path = AStarPlanner().plan(
            terrain, Position(0, 0), Position(4, 4)
        )
        self.assertEqual(path[0], Position(0, 0))
        self.assertEqual(path[-1], Position(4, 4))
        self.assertTrue(all(terrain.traversable(pos) for pos in path))

    def test_reports_unreachable_goal(self):
        grid = [
            [Cell.BASE, Cell.ROCK, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.ROCK, Cell.ROCK, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR],
            [Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.CLEAR, Cell.RESOURCE],
        ]
        terrain = TerrainMap(5, 5, grid)
        with self.assertRaises(NoPathError):
            AStarPlanner().plan(
                terrain, Position(0, 0), Position(4, 4)
            )

    def test_start_equals_goal(self):
        terrain = TerrainMap.generate(width=5, height=5, seed=4)
        self.assertEqual(
            AStarPlanner().plan(terrain, terrain.base, terrain.base),
            [terrain.base],
        )

if __name__ == "__main__":
    unittest.main()
