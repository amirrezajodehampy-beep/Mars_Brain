import unittest

from mars_brain.models import Position, RoverState
from mars_brain.power import PowerSystem
from mars_brain.safety import SafetyMonitor, SafetyViolation
from mars_brain.terrain import TerrainMap

class PowerSafetyTests(unittest.TestCase):
    def test_power_is_clamped(self):
        power = PowerSystem()
        self.assertEqual(power.consume(3.0, 5.0), 0.0)
        self.assertEqual(power.charge(98.0), 100.0)

    def test_route_reserve_policy(self):
        power = PowerSystem(reserve=15.0)
        self.assertTrue(power.route_is_safe(40.0, 10.0, 10.0))
        self.assertFalse(power.route_is_safe(30.0, 10.0, 10.0))

    def test_invalid_move_is_rejected(self):
        terrain = TerrainMap.generate(width=8, height=8, seed=8)
        monitor = SafetyMonitor(PowerSystem())
        with self.assertRaises(SafetyViolation):
            monitor.validate_move(
                terrain.base, Position(2, 0), terrain
            )

    def test_critical_battery_is_detected(self):
        terrain = TerrainMap.generate(seed=1)
        power = PowerSystem()
        state = RoverState(position=terrain.base, battery=power.critical)
        violations = SafetyMonitor(power).evaluate(state, terrain)
        self.assertTrue(any("critical" in item.lower() for item in violations))

if __name__ == "__main__":
    unittest.main()
