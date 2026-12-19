"""Runs validation cases, fills the validation template, writes output/validation-log.txt.

Expected values are hard-coded (computed independently with awk on the raw CSV),
observed values come from running the code. pass_fail is a real comparison.
"""
from pathlib import Path as _P
def _in(name):
    """Find an input in data/ or, if the folder layout is flat, next to this script."""
    return str(_P("data")/name) if (_P("data")/name).exists() else name

import csv
import json
import tempfile
from pathlib import Path

from sensor_interface import CsvSource, JsonSource, process

LOG = []
ROWS = []


def run(tid, case, expected, observe, evidence_note):
    observed = observe()
    ok = observed == expected
    LOG.append(f"{tid} {case}\n  expected: {expected}\n  observed: {observed}\n  result: {'PASS' if ok else 'FAIL'}")
    ROWS.append([tid, case, expected, observed, "pass" if ok else "fail",
                 f"{evidence_note}; see output/validation-log.txt {tid}"])


tmp = Path(tempfile.mkdtemp())
HEADER = "sample_id,timestamp,sensor,value,threshold,status\n"


def csv_file(name, body):
    p = tmp / name
    p.write_text(HEADER + body, encoding="utf-8")
    return p


def summary(src):
    a, r = process(src)
    return f"accepted={len(a)} rejected={len(r)}" + (f" codes={sorted({x.code for x in r})}" if r else "")


# T01 normal input: 24 records, 13 with value>threshold (awk count), sensors 8/7/9
def t01():
    a, r = process(CsvSource(_in("practice-data.csv")))
    over = sum(x.over_threshold for x in a)
    units = sorted({(x.sensor.value, x.unit) for x in a})
    return f"accepted={len(a)} rejected={len(r)} over_threshold={over} units={units}"


run("T01", "Normal input (practice-data.csv)",
    "accepted=24 rejected=0 over_threshold=13 units=[('current', 'A'), ('temperature', 'degC'), ('voltage', 'V')]",
    t01, "output/practice_validated.csv")

# T02 missing / empty input
run("T02", "Missing or empty input: header-only file",
    "accepted=0 rejected=0", lambda: summary(CsvSource(csv_file("empty.csv", ""))),
    "header-only CSV; no crash")
run("T02b", "Missing or empty input: empty value field is rejected, not filled",
    "accepted=0 rejected=1 codes=['MISSING_FIELD']",
    lambda: summary(CsvSource(csv_file("blank.csv", "SAMPLE-9001,2026-01-01T08:00:00Z,voltage,,60,open\n"))),
    "synthetic row with empty value")

# T03 constraint violation: voltage 150 V exceeds documented 0-100 V range
run("T03", "Constraint violation: voltage 150 V outside 0-100 V",
    "accepted=0 rejected=1 codes=['OUT_OF_RANGE']",
    lambda: summary(CsvSource(csv_file("range.csv", "SAMPLE-9002,2026-01-01T08:00:00Z,voltage,150,60,open\n"))),
    "synthetic row")

# Extra cases
run("T04", "Unknown sensor type 'pressure'",
    "accepted=0 rejected=1 codes=['UNKNOWN_SENSOR']",
    lambda: summary(CsvSource(csv_file("sensor.csv", "SAMPLE-9003,2026-01-01T08:00:00Z,pressure,10,60,open\n"))),
    "synthetic row")
run("T05", "Timestamp without timezone",
    "accepted=0 rejected=1 codes=['BAD_TIMESTAMP']",
    lambda: summary(CsvSource(csv_file("ts.csv", "SAMPLE-9004,2026-01-01 08:00:00,voltage,10,60,open\n"))),
    "synthetic row")
run("T06", "Invalid status 'done'",
    "accepted=0 rejected=1 codes=['BAD_STATUS']",
    lambda: summary(CsvSource(csv_file("status.csv", "SAMPLE-9005,2026-01-01T08:00:00Z,voltage,10,60,done\n"))),
    "synthetic row")
run("T07", "JSON mock-input.json gives same result as CSV (24 accepted, 13 over threshold)",
    "accepted=24 rejected=0 over_threshold=13",
    lambda: (lambda a, r: f"accepted={len(a)} rejected={len(r)} over_threshold={sum(x.over_threshold for x in a)}")(
        *process(JsonSource(_in("mock-input.json")))),
    _in("mock-input.json"))
run("T08", "sample_id preserved as text (leading zeros kept)",
    "SAMPLE-0001",
    lambda: process(CsvSource(_in("practice-data.csv")))[0][0].sample_id,
    "first record")

Path("output").mkdir(exist_ok=True)
Path("output/validation-log.txt").write_text("\n\n".join(LOG) + "\n", encoding="utf-8")
with open("output/validation-results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
    w.writerows(ROWS)
print("\n\n".join(LOG))
fails = [r for r in ROWS if r[4] == "fail"]
print(f"\n{len(ROWS) - len(fails)}/{len(ROWS)} passed")
raise SystemExit(1 if fails else 0)
