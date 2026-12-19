"""Original-to-output workflow: data/practice-data.csv -> output/*.csv"""
from pathlib import Path as _P
def _in(name):
    """Find an input in data/ or, if the folder layout is flat, next to this script."""
    return str(_P("data")/name) if (_P("data")/name).exists() else name

from sensor_interface import CsvSource, CsvSink, process

accepted, rejected = process(CsvSource(_in("practice-data.csv")))
CsvSink("output", "practice").write(accepted, rejected)
over = sum(r.over_threshold for r in accepted)
print(f"input=data/practice-data.csv accepted={len(accepted)} rejected={len(rejected)} over_threshold={over}")
print("wrote output/practice_validated.csv and output/practice_rejected.csv")
