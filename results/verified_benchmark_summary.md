Seven-run summary remains unchanged. Run 26 is a separate validation using the timestamp-instrumented script at commit `9a546706c25bcd81e3f4a4fc4921bda0fa3d7dff` and workflow [run 26](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52963738307). All six jobs (preparation, four configurations, aggregate) completed successfully. MySQL Community Server was 8.4.13. Each configuration loaded 24,386,900 rows, measured 100 repetitions for each of three workloads after warm-up, and ended with 24,436,900 rows after the 50,000-row insert.

### Run-26 query latency

All values are milliseconds. Percentiles are calculated from 100 measured query executions per workload/configuration. This run is not pooled with runs 17–23 because the benchmark script changed.

| Configuration | Workload | p50 | p95 | p99 |
|---|---|---:|---:|---:|
| Baseline | Card velocity | 7,589.57 | 7,634.07 | 7,656.11 |
| Baseline | High amount | 7,615.39 | 7,657.82 | 7,684.86 |
| Baseline | MCC activity | 7,586.84 | 7,623.94 | 7,641.68 |
| Indexed | Card velocity | 0.157 | 0.200 | 0.288 |
| Indexed | High amount | 5,009.43 | 5,010.20 | 5,011.31 |
| Indexed | MCC activity | 5,009.46 | 5,009.94 | 5,010.01 |
| Partitioned | Card velocity | 62.25 | 63.09 | 67.41 |
| Partitioned | High amount | 67.56 | 69.32 | 72.60 |
| Partitioned | MCC activity | 61.40 | 64.68 | 69.06 |
| Combined | Card velocity | 0.218 | 0.263 | 0.274 |
| Combined | High amount | 54.11 | 58.42 | 60.00 |
| Combined | MCC activity | 48.61 | 49.17 | 54.44 |

### Run-26 execution plans and interpretation

- Baseline: all three queries scanned approximately 24.4 million rows.
- Indexed: card velocity used a covering range scan on `idx_user_card_time`; high amount and MCC still scanned approximately 24.4 million rows. Their p50 values were about 5.01 seconds. `EXPLAIN ANALYZE` separately reported approximately 5.7 and 5.5 seconds. The benchmark script has no explicit per-query timeout setting; report these as measured query times, not timeouts.
- Partitioned: each time-window query scanned approximately 336,500 rows in the relevant 2020 partition.
- Combined: card velocity used the covering composite index; high amount and MCC scanned the selected partition. In this single run, combined p50 was lower than partition-only for high amount and MCC. This differs from the median pattern in runs 17–23 and must remain a separate observation.

### Run-26 insertion and overlap evidence

| Configuration | 50,000-row batch throughput (rows/s) | Concurrent samples | Verified overlaps |
|---|---:|---:|---:|
| Baseline | 121,631 | 3 | 1 |
| Indexed | 130,214 | 3 | 1 |
| Partitioned | 164,659 | 3 | 3 |
| Combined | 59,104 | 9 | 8 |

Across 18 timestamped query samples, 13 intervals intersected the writer interval. Combined had two overlaps among three card-velocity samples and three of three for each other workload. The other configurations had one sample per workload, with overlap counts 1/3 for baseline, 1/3 for indexed, and 3/3 for partitioned. This verifies interval intersection for those samples only; sample counts are too small for stable concurrent p95/p99 estimates. The 50,000-row insert remains a single-batch test, not sustained streaming throughput.

The aggregate artifact was `tabformer-mysql-benchmark-results` (artifact ID `18334705034`, SHA-256 `182637933c381c819a405f752acd942ed83ef7e404e89929a759083b14904764`). Configuration artifacts: baseline `18332465893`; indexed `18331949831`; partitioned `18334335449`; combined `18332374582`. Preserve `summary.json`, `latencies.csv`, `concurrent_latencies.csv`, and `explain_analyze.txt` for reproducibility.

### Updated status

Run 26 is complete and all four configuration artifacts have been inspected. The timestamp instrumentation improves overlap verification but does not establish sustained-concurrency performance. Remaining limitations include unknown hosted-runner CPU/RAM/storage allocations, one deterministic user-card pair and MCC, historical synthetic data, lack of deduplication sensitivity analysis, and unconfirmed archive-specific redistribution terms.