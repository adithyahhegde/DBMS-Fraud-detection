#!/usr/bin/env python3
import csv, json
from pathlib import Path
root=Path("artifacts"); rows=[]
for p in root.rglob("summary.json"):
    d=json.loads(p.read_text())
    for q in d.get("query_summary",[]):
        rows.append({"config":d["config"],"workload":q["workload"],"n":q["n"],
          "p50_ms":q["p50_ms"],"p95_ms":q["p95_ms"],"p99_ms":q["p99_ms"],
          "mean_ms":q["mean_ms"],"load_rows_per_second":d["load_rows_per_second"],
          "concurrent_insert_rows_per_second":d.get("concurrent_insert",{}).get("rows_per_second"),
          "table_data_length_bytes":d.get("table_data_length_bytes"),
          "table_index_length_bytes":d.get("table_index_length_bytes")})
if not rows: raise SystemExit("No successful benchmark summaries found")
out=Path("combined_results.csv")
with out.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(f"Wrote {len(rows)} config/workload summaries to {out}")
