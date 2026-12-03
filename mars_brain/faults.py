"""Fault injection, tracking and recovery."""

from __future__ import annotations

import random

from .models import Fault, FaultKind
from .sensors import SensorSuite

class FaultManager:
    def __init__(self, seed: int, max_recovery_attempts: int = 2):
        self._rng = random.Random(seed + 20_011)
        self.max_recovery_attempts = max_recovery_attempts
        self.active: Fault | None = None

    def inject(self, kind: FaultKind) -> Fault:
        messages = {
            FaultKind.SENSOR: "Sensor communication timeout",
            FaultKind.MOTOR: "Drive motor overcurrent",
            FaultKind.POWER: "Battery controller anomaly",
            FaultKind.NAVIGATION: "Navigation solution invalid",
        }
        recoverable = kind != FaultKind.POWER
        self.active = Fault(kind, messages[kind], recoverable=recoverable)
        return self.active

    def recover(self, sensors: SensorSuite) -> bool:
        fault = self.active
        if fault is None:
            return True
        if not fault.recoverable:
            return False

        fault.attempts += 1
        if fault.attempts > self.max_recovery_attempts:
            return False

        # Recovery is deterministic for a fixed seed.
        success = (
            fault.kind in {FaultKind.SENSOR, FaultKind.NAVIGATION}
            or self._rng.random() >= 0.25
        )
        if success:
            if fault.kind == FaultKind.SENSOR:
                sensors.reset()
            fault.active = False
            self.active = None
        return success
