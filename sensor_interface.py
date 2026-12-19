"""Virtual sensor interface for the simulated sensor monitor (Task 01).

All data is synthetic. Units and ranges below are DOCUMENTED ASSUMPTIONS:
the supplied data dictionary only says "value" is a fictional practice value.
Missing values are never replaced; bad records are rejected with a reason code.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterable, Iterator, Optional, Protocol

FIELDS = ("sample_id", "timestamp", "sensor", "value", "threshold", "status")


class SensorType(str, Enum):
    VOLTAGE = "voltage"
    CURRENT = "current"
    TEMPERATURE = "temperature"


class Status(str, Enum):
    OPEN = "open"
    PENDING = "pending"
    CLOSED = "closed"


# sensor -> (unit, min, max)  [assumed; inclusive range]
SENSOR_SPEC = {
    SensorType.VOLTAGE: ("V", 0.0, 100.0),
    SensorType.CURRENT: ("A", 0.0, 100.0),
    SensorType.TEMPERATURE: ("degC", -40.0, 125.0),
}


@dataclass(frozen=True)
class SensorReading:
    """A validated reading. Immutable."""
    sample_id: str          # text, never converted to a number
    timestamp: datetime     # timezone-aware UTC
    sensor: SensorType
    value: float            # in SENSOR_SPEC[sensor] unit
    threshold: float        # same unit as value
    status: Status

    @property
    def unit(self) -> str:
        return SENSOR_SPEC[self.sensor][0]

    @property
    def over_threshold(self) -> bool:
        """Assumed rule: alert condition is value strictly greater than threshold."""
        return self.value > self.threshold


@dataclass(frozen=True)
class Rejection:
    sample_id: str
    code: str     # MISSING_FIELD | BAD_TIMESTAMP | UNKNOWN_SENSOR | BAD_NUMBER | OUT_OF_RANGE | BAD_STATUS
    detail: str


# ---- Interfaces (structural types) -------------------------------------------------

class SensorSource(Protocol):
    """Yields raw records (dicts of str/number/None). Must not alter values."""
    def read(self) -> Iterator[dict]: ...


class Validator(Protocol):
    def validate(self, raw: dict) -> "SensorReading | Rejection": ...


class ReadingSink(Protocol):
    def write(self, accepted: Iterable[SensorReading], rejected: Iterable[Rejection]) -> None: ...


# ---- Sources -----------------------------------------------------------------------

class CsvSource:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read(self) -> Iterator[dict]:
        with self.path.open(newline="", encoding="utf-8") as f:
            yield from csv.DictReader(f)


class JsonSource:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def read(self) -> Iterator[dict]:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError("JSON input must be a list of records")
        yield from data


# ---- Validator ---------------------------------------------------------------------

def _blank(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


class DefaultValidator:
    def validate(self, raw: dict) -> SensorReading | Rejection:
        sid = str(raw.get("sample_id") or "").strip() or "<missing>"
        missing = [k for k in FIELDS if _blank(raw.get(k))]
        if missing:
            return Rejection(sid, "MISSING_FIELD", "missing: " + ",".join(missing))
        try:
            ts = datetime.fromisoformat(str(raw["timestamp"]).strip().replace("Z", "+00:00"))
            if ts.tzinfo is None:
                raise ValueError("no timezone")
            ts = ts.astimezone(timezone.utc)
        except ValueError:
            return Rejection(sid, "BAD_TIMESTAMP", f"not ISO-8601 with timezone: {raw['timestamp']!r}")
        try:
            sensor = SensorType(str(raw["sensor"]).strip().lower())
        except ValueError:
            return Rejection(sid, "UNKNOWN_SENSOR", f"unsupported sensor: {raw['sensor']!r}")
        try:
            value = float(raw["value"])
            threshold = float(raw["threshold"])
        except (TypeError, ValueError):
            return Rejection(sid, "BAD_NUMBER", f"non-numeric value/threshold: {raw['value']!r}/{raw['threshold']!r}")
        unit, lo, hi = SENSOR_SPEC[sensor]
        if not (lo <= value <= hi) or not (lo <= threshold <= hi):
            return Rejection(sid, "OUT_OF_RANGE",
                             f"{sensor.value} value={value} threshold={threshold} outside [{lo},{hi}] {unit}")
        try:
            status = Status(str(raw["status"]).strip().lower())
        except ValueError:
            return Rejection(sid, "BAD_STATUS", f"status not in open/pending/closed: {raw['status']!r}")
        return SensorReading(sid, ts, sensor, value, threshold, status)


# ---- Pipeline ----------------------------------------------------------------------

def process(source: SensorSource, validator: Optional[Validator] = None):
    validator = validator or DefaultValidator()
    accepted: list[SensorReading] = []
    rejected: list[Rejection] = []
    for raw in source.read():
        r = validator.validate(raw)
        (accepted if isinstance(r, SensorReading) else rejected).append(r)
    return accepted, rejected


class CsvSink:
    def __init__(self, out_dir: str | Path, stem: str = "readings"):
        self.out_dir = Path(out_dir)
        self.stem = stem

    def write(self, accepted, rejected) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        with (self.out_dir / f"{self.stem}_validated.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["sample_id", "timestamp", "sensor", "value", "unit", "threshold", "status", "over_threshold"])
            for r in accepted:
                w.writerow([r.sample_id, r.timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"), r.sensor.value,
                            f"{r.value:g}", r.unit, f"{r.threshold:g}", r.status.value, str(r.over_threshold).lower()])
        with (self.out_dir / f"{self.stem}_rejected.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["sample_id", "code", "detail"])
            for r in rejected:
                w.writerow([r.sample_id, r.code, r.detail])
