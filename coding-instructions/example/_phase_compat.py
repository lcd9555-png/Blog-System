"""Shared phase and unit compatibility helpers for guardrail gate tests."""

from __future__ import annotations

import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parent.parent.parent

PHASE_ORDER: list[str] = [
    "P0", "P1", "P2", "P3", "P4", "MVP", "Post-MVP",
    "P5", "P6", "P7", "P8",
    "OM1", "OM2", "OM3", "OM4",
    "FG0", "FG1", "FG2", "FG3", "FG4", "FG5", "FG6", "FG7", "FG8", "FG9",
    "FG10", "FG11", "FG12", "FG13", "FG14", "FG15", "FG16", "FG17",
    "FG18", "FG19", "FG20", "FG21", "FG22", "FG23", "FG24",
    "FG25", "FG26", "FG27", "FG28", "FG29", "FG30",
]
FG_ORDER: list[str] = [phase for phase in PHASE_ORDER if phase.startswith("FG")]


def _phase_rank(phase: str) -> int:
    if phase in PHASE_ORDER:
        return PHASE_ORDER.index(phase)

    fg_match = re.match(r"^FG(\d+)$", phase)
    if fg_match:
        return PHASE_ORDER.index("FG0") + int(fg_match.group(1))

    return -1


def phase_ge(current: str, target: str) -> bool:
    """Return True when current phase is at or beyond target."""
    current_rank = _phase_rank(current)
    target_rank = _phase_rank(target)
    return current_rank >= 0 and target_rank >= 0 and current_rank >= target_rank


def unit_phase_prefix(unit: str) -> str:
    """Extract phase prefix from DEV-STATE unit value."""
    match = re.match(r"^((?:FG\d+|P\d+|MVP|OM\d+))", unit)
    return match.group(1) if match else ""


def unit_ge(current_unit: str, target_phase: str) -> bool:
    """Return True when current unit belongs to target phase or later."""
    prefix = unit_phase_prefix(current_unit)
    return bool(prefix) and phase_ge(prefix, target_phase)


def read_dev_state_field(field: str, head_lines: int = 80) -> str:
    """Read scalar DEV-STATE header field via regex to avoid YAML parsing issues."""
    raw = (_ROOT / "_dev" / "DEV-STATE.yaml").read_text(encoding="utf-8")
    head = "\n".join(raw.splitlines()[:head_lines])
    match = re.search(rf'^\s*{re.escape(field)}:\s*["\']?([^"\'#\n]+)', head, re.MULTILINE)
    return match.group(1).strip() if match else ""
