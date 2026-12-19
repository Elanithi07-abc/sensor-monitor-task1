# Virtual Sensor Interface Spec (v1.0)

Project: Sensor monitor (simulated). All data is synthetic.

## 1. Record contract (`SensorReading`)

| Field | Type | Rule |
|---|---|---|
| sample_id | text | Required. Preserved as text, never parsed as a number. |
| timestamp | datetime (UTC) | Required. ISO-8601 **with** timezone, e.g. `2026-01-01T08:00:00Z`. |
| sensor | enum | Required. One of `voltage`, `current`, `temperature` (case-insensitive on input). |
| value | float | Required. Measured value in the sensor's unit (section 2). |
| threshold | float | Required. Alert limit, same unit and range as `value`. |
| status | enum | Required. One of `open`, `pending`, `closed`. |

Derived (read-only): `unit` (from sensor), `over_threshold = value > threshold`.

## 2. Units and valid ranges

The data dictionary does not state units ("fictional practice value"), so these are **documented assumptions**, chosen to fit the observed practice data (values 6 to 92).

| Sensor | Unit | Valid range (inclusive) |
|---|---|---|
| voltage | V | 0 to 100 |
| current | A | 0 to 100 |
| temperature | degC | -40 to 125 |

## 3. Interfaces

- `SensorSource.read() -> Iterator[dict]`: yields raw records without altering them. Implementations: `CsvSource`, `JsonSource`.
- `Validator.validate(raw) -> SensorReading | Rejection`: pure function, never raises on bad data.
- `ReadingSink.write(accepted, rejected)`: implementation `CsvSink`.
- `process(source, validator) -> (accepted, rejected)`: the pipeline.

## 4. Error handling (no silent fixes)

Missing or blank fields are **never filled**. The record is rejected with a reason code:

`MISSING_FIELD`, `BAD_TIMESTAMP`, `UNKNOWN_SENSOR`, `BAD_NUMBER`, `OUT_OF_RANGE`, `BAD_STATUS`.

Rejections go to `output/*_rejected.csv`; accepted records (with unit and `over_threshold` added) go to `output/*_validated.csv`.

## 5. Decisions and assumptions

1. Units and ranges as in section 2 (assumed).
2. Alert rule is strictly `value > threshold` (assumed; equal is not an alert).
3. `status` is workflow state only and does not affect validation or `over_threshold`.
4. Naive timestamps (no timezone) are rejected rather than guessed.
5. Threshold is per record and held to the same range as value.
6. The JSON mock input and the CSV practice data share one schema and give identical results (test T07).

## 6. Limitations

- Simulated only: no real hardware, sampling rates or calibration.
- Ranges are assumptions, not manufacturer specs.
- No duplicate `sample_id` detection or timestamp ordering checks.
- Single-threaded batch processing; no streaming.
