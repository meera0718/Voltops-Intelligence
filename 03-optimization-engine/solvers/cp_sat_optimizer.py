"""Compatibility wrapper forwarding to voltops_optimizer.engine."""
from __future__ import annotations

import sys
from pathlib import Path

_SRC = str(Path(__file__).resolve().parents[1] / "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from voltops_optimizer.engine import solve_joint_dispatch_and_charging  # noqa: E402

__all__ = ["solve_joint_dispatch_and_charging"]
