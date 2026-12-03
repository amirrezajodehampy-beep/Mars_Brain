import unittest

from mars_brain.models import Cell
from mars_brain.terrain import TerrainMap

class TerrainTests(unittest.TestCase):
    def test_generation_is_deterministic(self):
        first = TerrainMap.generate(seed=123)
        second = TerrainMap.generate(seed=123)
        self.assertEqual(first.grid, second.grid)

    def test_resources_are_reachable(self):
        terrain = TerrainMap.generate(seed=42, resources=3)
        reachable = terrain.reachable_from(terrain.base)
        self.assertEqual(len(terrain.resources()), 3)
        self.assertTrue(all(resource in reachable for resource in terrain.resources()))

    def test_base_and_corridor_are_valid(self):
        terrain = TerrainMap.generate(seed=7)
        self.assertEqual(terrain.cell(terrain.base), Cell.BASE)
        self.assertTrue(terrain.traversable(terrain.base))

if __name__ == "__main__":
    unittest.main()
