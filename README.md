# DBMS Fraud Detection — MySQL benchmark study

This repository contains the reproducible SQL and benchmark harness for the research study:

**Benchmarking MySQL for Near-Real-Time Credit Card Fraud Screening: An Experimental Study of Indexing, Partitioning and Concurrent Transaction Processing**

## Scope

This is a database-performance experiment, not a machine-learning accuracy comparison. The TabFormer `Is Fraud?` field is retained only as retrospective ground truth. It is not used in screening predicates, online rule inputs, or index design.

The benchmark compares four configurations:

1. `baseline` — primary key only;
2. `indexed` — baseline plus `(user_id, card_id, txn_timestamp)`;
3. `partitioned` — yearly range partitioning on `YEAR(txn_timestamp)`;
4. `combined` — yearly range partitioning plus `(user_id, card_id, txn_timestamp)`.

All configurations use the same column definitions and composite primary key `(source_row_no, txn_timestamp)`. The partitioned tables intentionally have no foreign keys. This avoids the InnoDB user-partitioning foreign-key restriction and ensures the partitioning column appears in the unique primary key.

## Run in GitHub Actions

Open **Actions → MySQL TabFormer benchmark → Run workflow**. The workflow downloads the original IBM archive from the public Box link (falling back to IBM's Git LFS distribution), verifies the gzip archive, audits the CSV, then runs each configuration sequentially as a separate matrix job with its own MySQL 8.4 service. Results are published as workflow artifacts.

If the Box link stops serving a direct archive, supply a direct download URL in the workflow input. Do not upload the 2+ GB extracted CSV to Git; it is deliberately excluded from version control.

## Local command

```bash
pip install mysql-connector-python
python scripts/audit_dataset.py --csv /path/to/card_transaction.v1.csv --out audit.json
python scripts/run_benchmark.py --csv /path/to/card_transaction.v1.csv --config baseline --password YOUR_PASSWORD
```

The import driver explicitly enables MySQL's server-side `local_infile` setting before issuing `LOAD DATA LOCAL INFILE`. The card-history query and supporting index use the composite `(user_id, card_id, txn_timestamp)` key because the audited `Card` values repeat across users. These corrections are part of the current research branch; benchmark results must be taken only from a workflow run whose commit includes them.

## Workloads and outputs

- Recent-card transaction count over a time window, filtering by both user and card;
- high-amount transaction count over a time window;
- merchant-category transaction count over a time window;
- `EXPLAIN ANALYZE` plans;
- repeated query latency (p50/p95/p99);
- bulk load throughput;
- one 50,000-row concurrent batch-insert test with screening queries;
- table data/index size and selected InnoDB status counters.

The current workflow passes 100 measured repetitions per workload after one warm-up query. Percentiles are descriptive summaries from one workflow execution per configuration; they are not independent-run confidence intervals. The concurrent batch test is a limited stress test, not a continuous production-rate transaction replay.

## Important limitations

- IBM TabFormer is synthetic data; it is not a live payment-network trace.
- Query patterns are controlled screening workloads, not a validated fraud model.
- The benchmark uses one `(user_id, card_id)` pair and one MCC selected deterministically from the source ordering for repeatability.
- The concurrent insert test uses a single 50,000-row batch; run 26 verified timestamp overlap for 13 of 18 sampled query intervals, but the sample is too small for stable concurrent p95/p99 estimates.
- The independent exact-duplicate audit found 66 duplicate rows beyond their first occurrences (66 duplicate pairs; approximately 0.00027%); these were retained. No deduplication sensitivity test has been performed.
- GitHub-hosted runner hardware is virtualised and may vary; conclusions must be limited to the observed environment.
- Results must not be described as real-world bank fraud-detection performance.

## Verified source-archive audit (31 December 2026)

The IBM Git LFS retrieval completed in GitHub Actions and the archive passed gzip/tar extraction. The downloaded `transactions.tgz` was 278,576,638 bytes (SHA-256: `e9f589a0958f40d60f81b1a2e8428db86e00c05755caf44fb055827976c0efa2`). It contained `card_transaction.v1.csv`, with an uncompressed size of 2,354,626,737 bytes.

The streaming audit read **24,386,900 transaction rows** and found **15 raw CSV columns**. The header exactly matched the source-column names read by IBM's preprocessing implementation. The label column contained 29,757 `Yes` and 24,357,143 `No` values (0.1220% Yes among labelled rows). There were 2,000 distinct user IDs, 9 distinct card ordinal values, and 6,139 distinct user-card pairs. The `Card` value is not globally unique; card-specific screening must therefore filter by both `User` and `Card`. No invalid amount or timestamp rows were counted by the first-pass parser. Blank values were present in `Errors?` (23,998,469), `Merchant State` (2,720,821), and `Zip` (2,878,135). The amount range was -500.00 to 12,390.50, with a parser-derived mean of 43.6340. The observed timestamp range was 1991-01-02 07:10 through 2020-02-28 23:58.

The first-pass audit did not measure exact duplicates. A subsequent independent exact-record audit found 66 duplicate rows beyond their first occurrences; those rows were retained in the benchmark imports. These are audit outputs from the retrieved archive, not a claim that every value is semantically valid.

The repository README describes 12 fields, while the downloaded raw CSV has 15 columns. IBM's `dataset/card.py` explains the model-ready transformation: it combines Year, Month, Day and Time into Timestamp, applies a log transform to Amount after flooring values below 1 to 1, encodes categorical fields, quantizes Timestamp and Amount, and selects 12 fields for model input. The MySQL benchmark imports the raw transaction fields instead of substituting this model-ready representation. See the [IBM preprocessing implementation](https://github.com/IBM-Labs/TabFormer/blob/main/dataset/card.py).

The dataset's separate redistribution/licence terms have not yet been established; the source-code repository licence must not be treated as proof of dataset licensing.

## Dataset provenance

IBM TabFormer repository: https://github.com/IBM/TabFormer  
Dataset access note: https://github.com/IBM/TabFormer/tree/main/data/credit_card  
Original paper: Padhi et al. (2021), *Tabular Transformers for Modeling Multivariate Time Series*, ICASSP 2021, DOI: 10.1109/ICASSP39728.2021.9414142.

Benchmark harness added in the `research/mysql-benchmark` branch. The workflow is also registered on the default branch so pushes to the research branch can execute it.

## Verified comparative results

Seven corrected GitHub Actions executions (runs 17–23) completed the four-configuration comparison using the same benchmark-script revision. Run 26 separately validated all four configurations with timestamp-based query/writer overlap instrumentation; it is not pooled into the seven-run series because the script revision changed.

The run-level percentile ranges, execution-plan observations, loading and batch-insert throughput, storage measurements, and run-26 overlap results are documented in [results/verified_benchmark_summary.md](results/verified_benchmark_summary.md). See [workflow runs 17–23](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions) and [workflow run 26](https://github.com/adithyahhegde/DBMS-Fraud-detection/actions/runs/52963738307).
