# Verified MySQL benchmark results — 31 December 2026

## Execution provenance

Two corrected GitHub Actions workflow executions completed successfully:

- [Run 17](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52926313658), commit `77857fac5ec3f3bc96a46fc369817d1615e1edcc`.
- [Run 19](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52931992712), commit `2d343e72e01ecc62c7edf7dc91e62710d503b22f`.

Both runs used MySQL Community Server 8.4.13 and loaded 24,386,900 source rows into each of four configurations. Each workload had one warm-up execution and 100 measured executions per configuration per workflow run. The workflow used GitHub-hosted virtual machines; exact CPU, RAM and storage allocation were not captured. Values below are observed run-level summaries, not pooled samples or confidence intervals.

## Query latency

Each cell is the range of the two workflow-level percentile values, in milliseconds.

| Configuration | Workload | p50 range | p95 range | p99 range |
|---|---|---:|---:|---:|
| Baseline | Card velocity | 4,933.80–7,265.22 | 4,934.50–7,286.74 | 4,936.35–7,294.22 |
| Baseline | High amount | 4,933.82–7,264.54 | 4,934.70–7,281.81 | 4,936.36–7,288.14 |
| Baseline | MCC activity | 4,933.80–7,651.04 | 4,934.72–7,685.70 | 4,936.35–7,691.10 |
| Indexed | Card velocity | 0.100–0.106 | 0.140–0.147 | 0.188–0.209 |
| Indexed | High amount | 5,009.38–7,376.71 | 5,010.86–7,395.45 | 5,011.45–7,398.18 |
| Indexed | MCC activity | 5,009.37–7,376.68 | 5,010.00–7,395.58 | 5,011.67–7,402.30 |
| Partitioned | Card velocity | 33.95–49.39 | 36.05–49.82 | 38.92–51.34 |
| Partitioned | High amount | 37.58–55.50 | 39.22–56.69 | 39.78–63.45 |
| Partitioned | MCC activity | 33.37–48.91 | 34.98–51.30 | 36.43–55.90 |
| Combined | Card velocity | 0.289–0.320 | 0.332–0.367 | 0.349–0.375 |
| Combined | High amount | 66.74–67.73 | 67.92–73.72 | 74.98–83.99 |
| Combined | MCC activity | 61.45–61.99 | 62.83–63.54 | 65.53–67.30 |

## Execution-plan observations

- Baseline: all three queries used a full-table scan of approximately 24.4 million rows.
- Indexed: the card-velocity query used a covering index range scan on `idx_user_card_time`; the high-amount and MCC queries still used full-table scans.
- Partitioned: the time-window predicates pruned the scan to the 2020 partition, where approximately 336,500 rows were examined rather than the full 24.4 million.
- Combined: card velocity used the composite covering index; the other two workloads scanned approximately 336,500 rows in the selected partition.

The selected card-velocity parameters were User 0 / Card 0; the selected MCC was 5300. The EXPLAIN output reported 12, 68 and 8,077 qualifying rows for the card-velocity, high-amount and MCC queries respectively in the representative plan executions.

## Loading, batch insertion and storage

| Configuration | Bulk-load throughput range (rows/s) | 50,000-row batch insert throughput range (rows/s) | Data length (GB, approx.) | Secondary index length (MB, approx.) |
|---|---:|---:|---:|---:|
| Baseline | 124,244–177,170 | 140,350–215,506 | 2.415 | 0 |
| Indexed | 144,138–145,721 | 51,463–135,974 | 2.414 | 654.3 |
| Partitioned | 123,157–175,753 | 133,502–247,589 | 2.426 | 0 |
| Combined | 96,588–99,167 | 94,960–100,159 | 2.426 | 666.8 |

The batch-insert rates are single-batch observations and varied across runs. They are not a stable sustained-write benchmark. SHOW TABLE STATUS values are engine-reported estimates, not exact filesystem measurements.

## Interpretation

1. The composite index is highly effective for the tested card-velocity query because its equality columns and timestamp range match the index order.
2. The same index does not improve the amount and MCC queries, whose predicates do not use its leading columns.
3. Time partitioning substantially reduces the number of rows examined by all three time-window queries in this dataset because the selected time windows fall within the 2020 partition.
4. The combined configuration does not outperform partitioning alone for the amount and MCC workloads in these runs, and it carries a secondary-index footprint of about 667 MB.
5. There is no single winner for every workload. The index is best for the tested card-history lookup; partitioning is better for the tested amount and MCC time-window scans.

## Limitations and validity

- Only one deterministic user-card pair and one MCC were selected; results may differ for other entities and selectivities.
- The time windows are anchored to the dataset's maximum timestamp.
- The two workflow executions are repeatability checks, not enough independent runs for formal statistical inference.
- GitHub-hosted runner hardware is virtualised and exact CPU, memory and storage allocations were not recorded.
- The concurrency test inserts one 50,000-row batch while a small number of screening queries are sampled. The writer can finish while a long query is executing, and per-query start/end timestamps were not recorded; therefore overlap for each recorded query cannot be verified. It does not represent a sustained multi-client transaction stream.
- No CPU, RAM or disk utilization profile was captured.
- The dataset is synthetic. The benchmark does not establish production banking performance or fraud-detection accuracy.

## Artifacts

The run pages above contain the per-configuration artifacts and the aggregate CSV. Preserve the raw `summary.json`, `latencies.csv`, `concurrent_latencies.csv` and `explain_analyze.txt` files when reproducing or extending the experiment.
