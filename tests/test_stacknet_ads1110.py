import pytest

from usb_adc_dfr1184.stacknet_ads1100 import StackNetADS1100Config
from usb_adc_dfr1184.stacknet_ads1110 import StackNetADS1110, bank_drivers_from_environment


def driver(monkeypatch, **changes):
    d = StackNetADS1110(StackNetADS1100Config("http://stacknet.local:8080"), 1)
    item = dict(
        channel=1,
        physical_input="PaHUB2.CH1.ADS1110.AIN",
        present=True,
        valid=True,
        ok=True,
        saturated=False,
        volts=6.1,
        adc_voltage=1,
        raw=16000,
        age_ms=500,
        unit="V",
    )
    item.update(changes)
    monkeypatch.setattr(
        d, "_payload", lambda: {"id": "pahub2-ads1110", "channels": [item], "ok": False}
    )
    return d


def test_selects_channel_independently_of_other_channel_errors(monkeypatch):
    r = driver(monkeypatch).read_adc()
    assert r.volts == 6.1
    assert r.physical_input == "PaHUB2.CH1.ADS1110.AIN"


@pytest.mark.parametrize(
    "change",
    [
        {"age_ms": 1001},
        {"age_ms": -1},
        {"volts": float("nan")},
        {"saturated": True},
        {"valid": False},
        {"unit": "raw"},
        {"physical_input": "wrong"},
        {"volts": 12.1},
    ],
)
def test_rejects_invalid_readings(monkeypatch, change):
    with pytest.raises(RuntimeError):
        driver(monkeypatch, **change).read_adc()


def test_explicit_mapping():
    result = bank_drivers_from_environment({"STACKNET_ADC_CHANNEL_MAP": '{"ai01":2,"ai02":0}'})
    assert result[1].physical_channel == 2
    assert result[2].physical_channel == 0
    assert 3 not in result


@pytest.mark.parametrize("mapping", ["[]", '{"ai04":0}', '{"ai02":3}', '{"ai02":true}'])
def test_invalid_mapping(mapping):
    with pytest.raises(ValueError):
        bank_drivers_from_environment({"STACKNET_ADC_CHANNEL_MAP": mapping})


def test_mixed_stack_preserves_boardnet_and_source_metadata(monkeypatch):
    from .test_stack import make_stack

    stack = make_stack()
    stack.bank_drivers = {2: driver(monkeypatch)}
    result = stack.read_all_adc()
    assert result[0]["physical_input"] == "MCP2221A.G1"
    assert result[1]["physical_input"] == "PaHUB2.CH1.ADS1110.AIN"
    assert result[1]["adapter"] == "stacknet-adc-ads1110"
    assert result[2]["physical_input"] == "DFR1184.AIN2"


def test_stacknet_failure_does_not_fallback_or_break_boardnet(monkeypatch):
    from .test_stack import make_stack

    stack = make_stack()
    stack.bank_drivers = {2: driver(monkeypatch, age_ms=2000)}
    result = stack.read_all_adc()
    assert "reading" in result[0] and "reading" in result[2]
    assert result[1]["ok"] is False
    assert result[1]["physical_input"] == "PaHUB2.CH1.ADS1110.AIN"
