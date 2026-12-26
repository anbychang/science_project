"""Read the 25 storms for Phase 4 B through the shared loader of Phase 4 one-orbit means."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "phase4-a" / "code"))
from load_storm_orbit_inputs import load_storm_orbit_inputs, storm_response  # noqa: E402,F401
