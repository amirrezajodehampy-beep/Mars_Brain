import tempfile
import unittest
from pathlib import Path

from mars_brain.memory import MissionStore
from mars_brain.mission import MissionPlanner
from mars_brain.pathfinding import AStarPlanner
from mars_brain.terrain import TerrainMap

class MemoryTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            store = MissionStore(path)
            terrain = TerrainMap.generate(seed=42)
            mission = MissionPlanner(AStarPlanner()).create_sample_mission(
                terrain, 42
            )
            store.save(mission)
            records = store.load()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["mission_id"], mission.mission_id)

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.json"
            path.write_text("{invalid", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                MissionStore(path).load()

if __name__ == "__main__":
    unittest.main()
