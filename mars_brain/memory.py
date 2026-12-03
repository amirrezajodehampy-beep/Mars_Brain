"""Atomic JSON mission-history persistence."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from .models import Mission

class MissionStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Could not read mission history: {exc}") from exc
        if not isinstance(data, list):
            raise RuntimeError("Mission history must contain a JSON list")
        return data

    def save(self, mission: Mission) -> None:
        records = self.load()
        records.append(mission.to_dict())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        try:
            temporary.write_text(
                json.dumps(records, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            os.replace(temporary, self.path)
        except OSError as exc:
            temporary.unlink(missing_ok=True)
            raise RuntimeError(f"Could not save mission history: {exc}") from exc

    def clear(self) -> None:
        self.path.unlink(missing_ok=True)
