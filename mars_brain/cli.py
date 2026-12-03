"""Command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .controller import RoverController
from .dashboard import TelemetryDashboard
from .logging_config import configure_logging
from .memory import MissionStore
from .mission import MissionPlanner
from .models import FaultKind, MissionStatus
from .pathfinding import AStarPlanner
from .terrain import TerrainMap

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mars-brain",
        description="Run the MARS-BRAIN autonomous rover simulation.",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--width", type=int, default=20)
    parser.add_argument("--height", type=int, default=12)
    parser.add_argument("--resources", type=int, default=3)
    parser.add_argument("--obstacle-rate", type=float, default=0.14)
    parser.add_argument("--hazard-rate", type=float, default=0.06)
    parser.add_argument("--max-ticks", type=int, default=300)
    parser.add_argument("--tick-delay", type=float, default=0.08)
    parser.add_argument(
        "--fault",
        choices=[fault.value for fault in FaultKind],
        help="Inject a simulated fault.",
    )
    parser.add_argument("--fault-tick", type=int, default=10)
    parser.add_argument(
        "--history-file",
        default="data/mission_history.json",
    )
    parser.add_argument("--log-file", default="logs/mars_brain.jsonl")
    parser.add_argument("--no-dashboard", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--clear-history", action="store_true")
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    store = MissionStore(Path(args.history_file))

    if args.clear_history:
        store.clear()
        print("Mission history cleared.")
        return 0

    if args.history:
        records = store.load()
        print(json.dumps(records, indent=2))
        return 0

    try:
        terrain = TerrainMap.generate(
            width=args.width,
            height=args.height,
            seed=args.seed,
            obstacle_rate=args.obstacle_rate,
            hazard_rate=args.hazard_rate,
            resources=args.resources,
        )
        planner = MissionPlanner(AStarPlanner())
        mission = planner.create_sample_mission(terrain, args.seed)
        logger = configure_logging(args.log_file, args.verbose)
        dashboard = TelemetryDashboard(not args.no_dashboard)
        controller = RoverController(
            terrain=terrain,
            mission=mission,
            store=store,
            logger=logger,
            dashboard=dashboard,
            seed=args.seed,
            tick_delay=args.tick_delay,
        )
        fault = FaultKind(args.fault) if args.fault else None
        result = controller.run(
            max_ticks=args.max_ticks,
            injected_fault=fault,
            fault_tick=args.fault_tick,
        )
    except (ValueError, RuntimeError) as exc:
        print(f"MARS-BRAIN configuration error: {exc}")
        return 2

    print(
        f"Mission {result.mission_id}: {result.status.value}; "
        f"ticks={result.ticks}; samples={result.samples_collected}; "
        f"reason={result.reason}"
    )
    return 0 if result.status == MissionStatus.COMPLETED else 1
