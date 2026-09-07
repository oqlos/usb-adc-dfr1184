"""Explicit per-channel mapping for the StackNet PaHUB2 ADS1110 bank."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass

from .stacknet_ads1100 import StackNetADS1100, StackNetADS1100Config


@dataclass(frozen=True)
class BankReading:
    channel: int
    input_name: str
    physical_input: str
    raw: int
    adc_voltage: float
    volts: float
    samples: int
    age_ms: float
    signed_volts: float
    clamped_to_zero: bool
    saturated: bool = False
    transport: str = "stacknet-pahub2+i2c"
    endpoint: str = ""

    def to_dict(self):
        return asdict(self)


class StackNetADS1110(StackNetADS1100):
    def __init__(self, config: StackNetADS1100Config, physical_channel: int):
        super().__init__(config)
        if type(physical_channel) is not int or physical_channel not in (0, 1, 2):
            raise ValueError("PaHUB2 channel must be 0, 1 or 2")
        self.physical_channel = physical_channel
        self.physical_input = f"PaHUB2.CH{physical_channel}.ADS1110.AIN"

    def read_adc(self, channel=1, samples=1):
        if channel != 1 or not 1 <= samples <= 10000:
            raise ValueError("Invalid logical driver channel or sample count")
        readings = []
        for _ in range(samples):
            payload = self._payload()
            matches = [
                c for c in payload.get("channels", []) if c.get("channel") == self.physical_channel
            ]
            if payload.get("id") != "pahub2-ads1110" or len(matches) != 1:
                raise RuntimeError("StackNet PaHUB2 channel missing or ambiguous")
            item = matches[0]
            if (
                item.get("physical_input") != self.physical_input
                or item.get("present") is not True
                or item.get("valid") is not True
                or item.get("ok") is not True
                or item.get("saturated") is not False
                or item.get("unit") != "V"
            ):
                raise RuntimeError("StackNet PaHUB2 channel unhealthy or identity mismatch")
            try:
                volts, adc, age = (float(item[k]) for k in ("volts", "adc_voltage", "age_ms"))
                raw = int(item["raw"])
            except (KeyError, ValueError, TypeError) as error:
                raise RuntimeError("StackNet PaHUB2 invalid numeric fields") from error
            if (
                not all(math.isfinite(v) for v in (volts, adc, age))
                or not 0 <= age <= 1000
                or not 0 <= volts <= 12
                or not -32768 <= raw <= 32767
            ):
                raise RuntimeError("StackNet PaHUB2 stale or out-of-range reading")
            readings.append((volts, adc, raw, age))
        return BankReading(
            channel=self.physical_channel,
            input_name="AIN",
            physical_input=self.physical_input,
            raw=round(sum(r[2] for r in readings) / samples),
            adc_voltage=sum(r[1] for r in readings) / samples,
            volts=sum(r[0] for r in readings) / samples,
            samples=samples,
            age_ms=max(r[3] for r in readings),
            signed_volts=sum(r[1] for r in readings) / samples * 6.1,
            clamped_to_zero=any(r[1] < 0 for r in readings),
            endpoint=self.config.endpoint,
        )

    def health(self):
        from .stacknet_ads1100 import StackNetADS1100Health

        try:
            self.read_adc()
            return StackNetADS1100Health(
                True, "connected", self.physical_input, "stacknet-pahub2+i2c", self.config.endpoint
            )
        except (RuntimeError, OSError) as error:
            return StackNetADS1100Health(
                False, "unavailable", str(error), "stacknet-pahub2+i2c", self.config.endpoint
            )


def bank_drivers_from_environment(environ):
    mapping = json.loads(environ.get("STACKNET_ADC_CHANNEL_MAP", "{}"))
    if not isinstance(mapping, dict) or any(k not in ("ai01", "ai02", "ai03") for k in mapping):
        raise ValueError("STACKNET_ADC_CHANNEL_MAP must map ai01/ai02/ai03 to PaHUB2 channels")
    if not mapping:
        return {}
    config = StackNetADS1100Config(
        environ.get("STACKNET_ADC_URL", "http://stacknet.local:8080"),
        float(environ.get("STACKNET_ADC_TIMEOUT", "0.8")),
    )
    return {int(k[2:]): StackNetADS1110(config, v) for k, v in mapping.items()}
