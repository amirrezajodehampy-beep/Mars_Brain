import logging
import tempfile
import unittest
from pathlib import Path

from mars_brain.controller import RoverController
from mars_brain.dashboard import TelemetryDashboard
from mars_brain.memory import MissionStore
from mars_brain.mission import MissionPlanner
from mars_brain.models import FaultKind, MissionStatus
from mars_brain.pathfinding import AStarPlanner
from mars_brain.terrain import TerrainMap

class ControllerTests(unittest.TestCase):
    def make_controller(self, directory, seed=42):
        terrain = TerrainMap.generate(seed=seed)
        mission = MissionPlanner(AStarPlanner()).create_sample_mission(
            terrain, seed
        )
        logger = logging.getLogger(f"test-{seed}-{id(terrain)}")
        logger.handlers.clear()
        logger.addHandler(logging.NullHandler())
        return RoverController(
            terrain=terrain,
            mission=mission,
            store=MissionStore(Path(directory) / "history.json"),
            logger=logger,
            dashboard=TelemetryDashboard(False),
            seed=seed,
            tick_delay=0,
        )

    def test_complete_mission(self):
        with tempfile.TemporaryDirectory() as directory:
            controller = self.make_controller(directory)
            result = controller.run(max_ticks=300)
            self.assertEqual(result.status, MissionStatus.COMPLETED)
            self.assertEqual(result.samples_collected, 1)
            self.assertEqual(controller.state.position, controller.terrain.base)
            self.assertFalse(controller.state.emergency_stop)

    def test_sensor_fault_recovers(self):
        with tempfile.TemporaryDirectory() as directory:
            controller = self.make_controller(directory)
            result = controller.run(
                max_ticks=300,
                injected_fault=FaultKind.SENSOR,
                fault_tick=2,
            )
            self.assertEqual(result.status, MissionStatus.COMPLETED)
            self.assertTrue(
                any("Recovered" in event for event in result.events)
            )

    def test_power_fault_stops_mission(self):
        with tempfile.TemporaryDirectory() as directory:
            controller = self.make_controller(directory)
            result = controller.run(
                max_ticks=300,
                injected_fault=FaultKind.POWER,
                fault_tick=2,
            )
            self.assertEqual(result.status, MissionStatus.FAILED)
            self.assertTrue(controller.state.emergency_stop)

if __name__ == "__main__":
    unittest.main()
