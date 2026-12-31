# Verified MySQL benchmark results — seven-run consolidation (31 December 2026)

## Execution provenance

Seven corrected GitHub Actions executions completed successfully: [run 17](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52926313658), [run 18](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52931987747), [run 19](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52931992712), [run 20](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52941509473), [run 21](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52941513622), [run 22](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52941628492), and [run 23](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52941712942).

All seven used MySQL Community Server 8.4.13, the same benchmark-script blob `d8db2b41b694cb158f2b9481b52580489111d26f`, and four configurations: baseline, indexed, partitioned, and combined. Each configuration loaded 24,386,900 source rows. Each workload had one warm-up and 100 measured executions per configuration per run: 7 × 4 × 3 × 100 = 8,400 measured query observations. The seven runs are repeatability observations on GitHub-hosted virtual machines, not independent controlled-hardware trials or a basis for formal confidence intervals. Exact CPU, RAM and storage allocations were not captured.

## Query latency

Each range is the minimum-to-maximum of the seven workflow-level percentile values in milliseconds. The median column is the median of the seven run-level p50 values; no raw observations are pooled.

| Configuration | Workload | p50 range | Median run p50 | p95 range | p99 range |
|---|---|---:|---:|---:|---:|
| Baseline | Card velocity | 4,933.83–7,712.23 | 7,520.95 | 4,934.50–9,658.44 | 4,937.41–10,508.13 |
| Baseline | High amount | 4,933.82–7,882.36 | 7,546.35 | 4,934.70–10,895.38 | 4,936.36–12,245.18 |
| Baseline | MCC activity | 4,933.80–7,706.36 | 7,528.25 | 4,934.72–9,437.17 | 4,936.35–10,764.17 |
| Indexed | Card velocity | 0.100–0.335 | 0.137 | 0.136–0.363 | 0.188–0.409 |
| Indexed | High amount | 5,009.38–7,854.45 | 7,376.71 | 5,010.86–11,261.68 | 5,011.45–17,935.20 |
| Indexed | MCC activity | 5,009.37–7,801.10 | 7,376.68 | 5,010.00–11,915.23 | 5,011.67–13,449.99 |
| Partitioned | Card velocity | 33.58–61.80 | 49.39 | 34.51–62.77 | 35.96–65.83 |
| Partitioned | High amount | 36.86–67.55 | 55.50 | 38.16–68.35 | 39.78–74.32 |
| Partitioned | MCC activity | 33.05–61.79 | 48.91 | 34.28–64.03 | 35.78–69.76 |
| Combined | Card velocity | 0.115–0.320 | 0.318 | 0.179–0.367 | 0.226–0.414 |
| Combined | High amount | 46.05–67.93 | 66.83 | 47.34–74.59 | 49.52–83.99 |
| Combined | MCC activity | 41.36–62.41 | 61.45 | 41.84–63.86 | 43.67–69.46 |

## Execution-plan observations

- Baseline: all three queries used full-table scans of approximately 24.4 million rows.
- Indexed: the card-velocity query used a covering index range scan on `idx_user_card_time`; high-amount and MCC queries continued to use full-table scans.
- Partitioned: time-window predicates pruned the scan to the relevant 2020 partition, where approximately 336,500 rows were examined.
- Combined: card velocity used the composite covering index; the amount and MCC queries scanned the selected partition.

The deterministic parameters were User 0 / Card 0 for card velocity and MCC 5300 for the MCC query. The high-amount threshold was 500. The time windows were anchored to the dataset's maximum timestamp. These are controlled workload parameters, not validated fraud indicators.

## Paired interpretation

The composite index is highly effective for the tested card-velocity lookup: median run-level p50 was 0.137 ms, compared with 7,520.95 ms for baseline. It does not improve the high-amount or MCC predicates because those predicates do not constrain the index's leading columns.

Partitioning reduced rows examined for the tested time-window queries. Within each paired run, the baseline-to-partitioned p50 ratio had a median of 136.9× for high amount (range 88.9×–204.7×) and 150.0× for MCC activity (range 100.9×–229.3×).

The combined design had higher median run-level p50 than partitioning alone for high amount (66.83 vs 55.50 ms) and MCC activity (61.45 vs 48.91 ms). This pattern was not universal: in run 21, combined was marginally faster by about 0.52 ms for high amount and 0.30 ms for MCC. Therefore, say that partitioning alone was generally faster across the paired results, not that it was faster in every run.

## Loading, batch insertion and storage

| Configuration | Bulk-load throughput range (rows/s) | Single 50,000-row batch insert range (rows/s) | Approx. table data length (GB) | Secondary index length (MB) |
|---|---:|---:|---:|---:|
| Baseline | 120,792–177,170 | 136,542–215,506 | 2.415 | 0 |
| Indexed | 98,949–145,721 | 39,787–135,974 | 2.414 | 654.3 |
| Partitioned | 119,147–175,753 | 123,017–247,589 | 2.426 | 0 |
| Combined | 96,588–147,306 | 56,094–146,084 | 2.426 | 666.8 |

Each of the 28 configuration-run combinations completed one 50,000-row batch insert without a reported insert error and ended with 24,436,900 rows. Throughput varied materially across workflow executions. These single-batch measurements are not a sustained write benchmark and should not be used to establish a universal insertion ranking. `SHOW TABLE STATUS` values are engine-reported estimates, not exact filesystem measurements.

## Dataset audit

The downloaded archive contained `card_transaction.v1.csv`: 24,386,900 rows and 15 raw columns. The audit recorded 29,757 positive labels (0.1220204%), 2,000 users, nine Card ordinal values, and 6,139 distinct (User, Card) pairs. There were 66 exact duplicate records beyond their first occurrences (66 duplicate pairs; 0.00027%); these rows were retained in all benchmark loads. The audit parser found no invalid amount or timestamp rows. Blank values were recorded in `Errors?` (23,998,469), `Merchant State` (2,720,821), and `Zip` (2,878,135). The raw 15-column schema is distinct from IBM's 12-field model-ready representation.

The source fraud label `Is Fraud?` is used only for retrospective dataset profiling. It is not included in screening predicates or index design.

## Limitations

- Only one deterministic user-card pair and one MCC were tested; results may differ for other entities and selectivities.
- The time windows are anchored to the dataset maximum timestamp, which lies in 2020.
- The seven runs provide repeatability observations but not controlled independent replications or formal statistical inference.
- GitHub-hosted runner CPU, memory and storage allocations were not captured.
- The concurrent sampler recorded only one to three query samples per workload and configuration-run combination. Query start/end times relative to the writer were not recorded, so overlap for each sample cannot be verified. No stable concurrent p95 or p99 claim is justified.
- No CPU, RAM, disk-I/O or lock-wait profile was captured.
- The dataset is synthetic and historical; these results do not establish production banking performance or fraud-detection accuracy.
- The root IBM-Labs repository contains an Apache-2.0 licence, but the separate data archive has no embedded licence notice and its dataset-specific redistribution terms remain unconfirmed.
- The 66 duplicate rows were retained; no deduplication sensitivity experiment was performed.

## Reproducibility artifacts

The seven workflow pages linked above retain per-configuration artifacts. The consolidated run-level table is stored as `verified_benchmark_run_summaries_v0.11.csv` in the research Library. Preserve `summary.json`, `latencies.csv`, `concurrent_latencies.csv` and `explain_analyze.txt` when reproducing or extending the experiment.


## Follow-up concurrency instrumentation (post runs 17–23)

The original seven-run results above remain unchanged. Their query samples were collected while a 50,000-row insert thread was active, but the original artifacts did not record per-query and writer start/end timestamps. Therefore, those observations cannot establish which individual query samples actually overlapped the insert transaction.

A follow-up harness revision now records monotonic nanosecond start/end timestamps for each sampled query and the writer transaction. After the writer thread joins, each query interval is compared with the writer interval; only intersecting intervals are counted as verified overlaps. The new summary reports total samples, verified-overlap sample count and percentage, plus p50/p95 for the overlapping subset separately from all samples. These fields will be available only in workflow runs using the revised script. Do not retroactively describe runs 17–25 as timestamp-verified concurrency evidence.

The workflow trigger is also restricted to changes under `.github/workflows/mysql-benchmark.yml` and `scripts/**`, preventing manuscript, result-summary and other documentation-only commits from launching another full benchmark matrix.

## Run 26 — completed timestamp-instrumented validation

Run 26 completed successfully at commit `9a546706c25bcd81e3f4a4fc4921bda0fa3d7dff`: [GitHub Actions run 26](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52963738307). The preparation job, all four benchmark configurations and the aggregate job succeeded. MySQL Community Server was 8.4.13. Each configuration loaded 24,386,900 source rows, measured 100 repetitions for each of three workloads after one warm-up, and ended with 24,436,900 rows after the 50,000-row insert. This run is separate from runs 17–23 because it uses the revised timestamp-instrumented script.

### Run-26 query latency

All values are milliseconds; p50, p95 and p99 are calculated from 100 measured executions per workload/configuration.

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

### Run-26 execution plans

- Baseline: all three queries scanned approximately 24.4 million rows.
- Indexed: card velocity used a covering range scan on `idx_user_card_time`; high amount and MCC still scanned approximately 24.4 million rows. Their p50 values were about 5.01 seconds. Separate `EXPLAIN ANALYZE` executions reported approximately 5.7 and 5.5 seconds. The benchmark script contains no explicit per-query timeout setting, so these are reported as measured query execution times, not timeouts.
- Partitioned: time-window queries scanned approximately 336,500 rows in the relevant 2020 partition.
- Combined: card velocity used the covering composite index; high amount and MCC scanned the selected partition. In this single run, combined p50 was lower than partition-only for high amount and MCC. This differs from the median pattern in runs 17–23 and is not pooled with that series.

### Run-26 insertion and timestamp-verified overlap

| Configuration | 50,000-row batch throughput (rows/s) | Concurrent samples | Verified overlaps |
|---|---:|---:|---:|
| Baseline | 121,631 | 3 | 1 |
| Indexed | 130,214 | 3 | 1 |
| Partitioned | 164,659 | 3 | 3 |
| Combined | 59,104 | 9 | 8 |

Across 18 timestamped query samples, 13 query intervals intersected the writer interval. Combined had two overlaps among three card-velocity samples and three of three for each other workload. Baseline had one overlap (card velocity), indexed had one (high amount), and partitioned had three. The small sample counts do not support stable concurrent p95/p99 estimates. The 50,000-row insert remains a single-batch test, not sustained streaming throughput.

The aggregate artifact was `tabformer-mysql-benchmark-results` (artifact ID `18334705034`, SHA-256 `182637933c381c819a405f752acd942ed83ef7e404e89929a759083b14904764`). Configuration artifacts: baseline `18332465893`; indexed `18331949831`; partitioned `18334335449`; combined `18332374582`. Preserve `summary.json`, `latencies.csv`, `concurrent_latencies.csv` and `explain_analyze.txt` for reproduction.

Run 26 closes the execution-status gap and verifies interval intersection for its sampled queries. It does not establish sustained-concurrency performance. Unknown hosted-runner CPU/RAM/storage allocations, one deterministic user-card pair and MCC, historical synthetic data, lack of deduplication sensitivity analysis, and unconfirmed archive-specific redistribution terms remain limitations.
