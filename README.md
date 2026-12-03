# MARS-BRAIN

**Autonomous Mars Rover Intelligence System, Version 1.0**

MARS-BRAIN is a deterministic, dependency-light Python simulation of an
autonomous planetary rover. It combines terrain generation, simulated sensors,
A* route planning, mission execution, battery management, fault recovery,
persistent mission history, structured logging, safety monitoring and a
terminal telemetry dashboard.

It is a software simulation and portfolio project. It does not use physical
sensors, contain NASA technology, or claim real-world autonomous-driving
capability.

## Features

- Seeded Mars-like terrain with rocks, hazardous cells, resources and a base
- Four-neighbour A* path planning with terrain-weighted movement costs
- Noisy but deterministic proximity, terrain and resource sensors
- Goal-oriented mission planning and autonomous task execution
- Battery use, solar charging and reserve-energy route checks
- Emergency-stop latch and independent safety monitor
- Fault injection, detection and bounded recovery attempts
- Atomic JSON persistence for mission history
- JSON Lines structured logs
- Live ANSI terminal telemetry dashboard
- Standard-library runtime with no mandatory third-party dependencies
- Unit and integration tests

## Architecture

CLI
 └── RoverController
      ├── MissionPlanner
      ├── AStarPlanner
      ├── SensorSuite
      ├── PowerSystem
      ├── SafetyMonitor
      ├── FaultManager
      ├── MissionStore
      └── TelemetryDashboard
             │
             └── TerrainMap

The controller advances the simulation one discrete tick at a time. It senses
the local environment, evaluates safety constraints, recovers recoverable
faults, selects a mission task, plans a route and executes one action.

## Project layout

mars-brain/
├── mars_brain/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── controller.py
│   ├── dashboard.py
│   ├── faults.py
│   ├── logging_config.py
│   ├── memory.py
│   ├── mission.py
│   ├── models.py
│   ├── pathfinding.py
│   ├── power.py
│   ├── safety.py
│   ├── sensors.py
│   └── terrain.py
├── tests/
├── data/
├── logs/
├── pyproject.toml
├── requirements-dev.txt
├── LICENSE
└── README.md

## Requirements

- Python 3.10 or newer
- Linux, macOS or Windows terminal
- No mandatory runtime packages

Linux Mint XFCE ships the required terminal and Python tooling through its
normal package repositories.

## Installation

### Isolated installation

cd mars-brain
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .

### Run directly without installation

cd mars-brain
python3 -m mars_brain --no-dashboard

## Usage

Run the default sample-collection mission:

mars-brain

Run reproducibly with a fixed seed:

mars-brain --seed 42 --width 20 --height 12 --max-ticks 300

Disable the updating dashboard and emit concise telemetry:

mars-brain --no-dashboard

Inject a recoverable sensor fault:

mars-brain --fault sensor --fault-tick 8 --no-dashboard

Inject a motor fault:

mars-brain --fault motor --fault-tick 12 --no-dashboard

Inspect mission history:

mars-brain --history

Clear saved mission history:

mars-brain --clear-history

Show all options:

mars-brain --help

## Mission lifecycle

The built-in mission performs these tasks:

1. Navigate from base to the nearest reachable resource.
2. Collect the resource sample.
3. Return to base.
4. Recharge when battery policy requires it.
5. Mark the mission successful once all required tasks are complete.

The controller refuses routes that violate its energy reserve. Critical battery,
invalid position, unrecoverable faults and unsafe movement trigger an emergency
stop.

## Determinism

The same seed and command-line configuration produce the same terrain,
resource placement, sensor noise and fault-recovery sequence. Timestamps and
generated mission IDs are intentionally not deterministic.

## Data and logs

- `data/mission_history.json`: atomic persistent mission records
- `logs/mars_brain.jsonl`: one JSON object per log line

Paths can be overridden with command-line options.

## Testing

Install the development dependency and run:

python -m pip install -r requirements-dev.txt
pytest

Standard-library smoke testing is also possible:

python -m unittest discover -s tests -v

## Screenshot guidance

Recommended portfolio screenshots:

1. Run `mars-brain --seed 42` in a terminal at least 100 columns wide.
2. Capture the terrain, rover marker, battery gauge, current task and sensor
   panel in one frame.
3. Run with `--fault sensor --fault-tick 8` and capture the recovery state.
4. Run `mars-brain --history` and capture the completed mission record.
5. Avoid presenting screenshots as physical rover telemetry.

## Safety model

Version 1.0 includes simulation-level safeguards:

- Emergency-stop latch requiring an explicit reset
- Boundary and obstacle checks before every movement
- Critical-energy threshold
- Reserve-energy route policy
- Sensor validity checks
- Recovery-attempt limits
- Structured records for safety events

These mechanisms are educational and are not certified for physical robots or
safety-critical systems.

## Limitations

- Grid-based two-dimensional world
- Four-direction movement only
- Simplified solar charging and energy model
- Simulated sensors without hardware interfaces
- Single-rover, single-process execution
- Terminal dashboard rather than a web interface
- No machine-learning model

## Roadmap

- Dynamic obstacles and route replanning
- Multi-rover coordination
- Elevation and slope-aware traversal
- Communications delay simulation
- Pluggable hardware abstraction interfaces
- Mission replay and telemetry export
- Property-based and long-duration simulation testing

## License

MIT. See `LICENSE`.
