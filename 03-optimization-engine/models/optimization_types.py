"""Compatibility wrapper forwarding to voltops_optimizer.models."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from voltops_optimizer.models.inputs import (  # noqa: E402, F401
    ChargerInput,
    ObjectiveMode,
    OptimizationRequest,
    OrderInput,
    TariffSlotInput,
    VehicleInput,
)
from voltops_optimizer.models.outputs import (  # noqa: E402, F401
    AssignmentOutput,
    ExplanationCard,
    ObjectiveBreakdown,
    OptimizationResult,
    ScenarioMetricOutput,
    ScheduleOutput,
    SolverStatus,
)
