"""Evidence-only unit and sim-vs-physical contract for DFR1184 ADC (INV-04)."""

from __future__ import annotations

import math
from typing import Any, Mapping

EVIDENCE_SCHEMA = "oqlos.usb-adc-dfr1184.evidence/v1"
VALID_MODES: frozenset[str] = frozenset({"sim", "physical"})
ALLOWED_UNITS: frozenset[str] = frozenset({"V", "mV", "A", "mA"})
EVIDENCE_ONLY_KEYS: frozenset[str] = frozenset({"model", "mode", "unit", "value", "source", "timestamp"})


def merge_evidence_attributes(
    *,
    source: str,
    model: str,
    mode: str,
    unit: str,
    value: int | float,
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    """Validate sim/physical mode and unit, merging evidence attributes only (never control)."""
    if not source.strip() or not model.strip():
        raise ValueError("source and model must be non-empty")
    if mode not in VALID_MODES:
        raise ValueError(f"mode must be one of {sorted(VALID_MODES)}, got {mode!r}")
    if unit not in ALLOWED_UNITS:
        raise ValueError(f"unsupported unit: {unit!r}")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise ValueError("value must be a finite number")

    evidence_attrs = {k: v for k, v in payload.items() if k in EVIDENCE_ONLY_KEYS}
    dropped_control_keys = sorted(k for k in payload if k not in EVIDENCE_ONLY_KEYS)
    return {
        "schema": EVIDENCE_SCHEMA,
        "owner": "github:oqlos/usb-adc-dfr1184",
        "source": source.strip(),
        "model": model.strip(),
        "mode": mode,
        "is_physical": mode == "physical",
        "unit": unit,
        "value": float(value),
        "evidence_attributes": evidence_attrs,
        "dropped_control_keys": dropped_control_keys,
        "control_merged": False,
        "deployment_verified": False,
    }
