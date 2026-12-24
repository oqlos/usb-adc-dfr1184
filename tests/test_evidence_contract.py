"""Tests for INV-04 DFR1184 sim-vs-physical and evidence-only merge contract."""

import pytest

from usb_adc_dfr1184.evidence_contract import merge_evidence_attributes


def test_merges_only_evidence_and_distinguishes_sim_from_physical():
    sim = merge_evidence_attributes(
        source="fixture:dfr1184-73a5ab7",
        model="DFR1184",
        mode="sim",
        unit="mV",
        value=3300.0,
        payload={"timestamp": "2026-12-24T10:00:00Z", "actuate_relay": True},
    )
    assert sim["owner"] == "github:oqlos/usb-adc-dfr1184"
    assert sim["is_physical"] is False
    assert sim["control_merged"] is False
    assert sim["dropped_control_keys"] == ["actuate_relay"]
    assert "actuate_relay" not in sim["evidence_attributes"]

    phys = merge_evidence_attributes(
        source="fixture:dfr1184-73a5ab7",
        model="DFR1184",
        mode="physical",
        unit="V",
        value=3.3,
        payload={},
    )
    assert phys["is_physical"] is True

    with pytest.raises(ValueError, match="unsupported unit"):
        merge_evidence_attributes(
            source="fixture:x", model="DFR1184", mode="sim", unit="bananas", value=1.0, payload={}
        )
