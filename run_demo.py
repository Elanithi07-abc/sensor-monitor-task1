"""Original-to-output workflow: data/practice-data.csv -> output/*.csv"""
from sensor_interface import CsvSource, CsvSink, process

accepted, rejected = process(CsvSource("data/practice-data.csv"))
CsvSink("output", "practice").write(accepted, rejected)
over = sum(r.over_threshold for r in accepted)
print(f"input=data/practice-data.csv accepted={len(accepted)} rejected={len(rejected)} over_threshold={over}")
print("wrote output/practice_validated.csv and output/practice_rejected.csv")
