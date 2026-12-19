# Sensor Monitor (simulated): Task 01, Define Interfaces

Deliverable: **[INTERFACE_SPEC.md](INTERFACE_SPEC.md)** (virtual sensor interface and units), plus a reference implementation and validation evidence. All data is synthetic.

## Workflow (original to output)

```
data/practice-data.csv  --CsvSource-->  DefaultValidator  -->  CsvSink
   (original, untouched)                                   output/practice_validated.csv
                                                           output/practice_rejected.csv
```

## Reproduce

Requires Python 3.9+ and the standard library only.

```
python3 run_demo.py          # original -> output
python3 run_validation.py    # 9 test cases -> output/validation-results.csv + validation-log.txt
```

## Files

| Path | Purpose |
|---|---|
| `sensor_interface.py` | Interfaces, data model, validator, sources, sink |
| `run_demo.py` | Runs the workflow on the practice data |
| `run_validation.py` | Runs validation cases and records expected vs observed |
| `data/` | Original supplied inputs (unchanged): practice CSV, mock JSON, data dictionary, validation template |
| `output/validation-results.csv` | Completed validation template (T01 to T08, plus T02b) |
| `output/validation-log.txt` | Raw evidence for each test |

## Validation summary

Required cases: T01 normal input (24 accepted, 13 over threshold, expected count computed independently with awk), T02/T02b empty and blank input, T03 out-of-range voltage. Extra cases cover unknown sensor, bad timestamp, bad status, JSON/CSV parity and sample_id text preservation. 9 of 9 passed. Tests T02 to T06 use clearly labeled synthetic rows (`SAMPLE-9xxx`) generated in a temp folder.

## Assumptions and limitations

See sections 5 and 6 of the spec. Main points: units and ranges are assumed because the data dictionary gives none; alert rule is `value > threshold`; no real hardware.
