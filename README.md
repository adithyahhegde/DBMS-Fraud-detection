# DBMS Fraud Detection — MySQL benchmark study

This repository contains the reproducible SQL and benchmark harness for the research study:

**Benchmarking MySQL for Near-Real-Time Credit Card Fraud Screening: An Experimental Study of Indexing, Partitioning and Concurrent Transaction Processing**

## Scope

This is a database-performance experiment, not a machine-learning accuracy comparison. The TabFormer \`Is Fraud?\` field is retained only as retrospective ground truth. It is not used in screening predicates, online rule inputs, or index design.

The benchmark compares four configurations:

1. \`baseline\` — primary key only;
2. \`indexed\` — baseline plus \`(card_id, txn_timestamp)\`;
3. \`partitioned\` — yearly range partitioning on \`YEAR(txn_timestamp)\`;
4. \`combined\` — yearly range partitioning plus \`(card_id, txn_timestamp)\`.

All configurations use the same column definitions and composite primary key \`(source_row_no, txn_timestamp)\`. The partitioned tables intentionally have no foreign keys. This avoids the InnoDB user-partitioning foreign-key restriction and ensures the partitioning column appears in the unique primary key.

## Run in GitHub Actions

Open **Actions → MySQL TabFormer benchmark → Run workflow**. The workflow downloads the original IBM archive from the public Box link, verifies the gzip archive, audits the CSV, then runs each configuration on a separate MySQL 8.4 service runner (one configuration at a time). Results are published as workflow artifacts.

If the Box link stops serving a direct archive, supply a direct download URL in the workflow input. Do not upload the 2+ GB extracted CSV to Git; it is deliberately excluded from version control.

## Local command

\`\`\`bash
pip install mysql-connector-python
python scripts/audit_dataset.py --csv /path/to/card_transaction.v1.csv --out audit.json
python scripts/run_benchmark.py --csv /path/to/card_transaction.v1.csv --config baseline --password YOUR_PASSWORD
\`\`\`

## Workloads and outputs

- Recent-card transaction count over a time window;
- high-amount transaction count over a time window;
- merchant-category transaction count over a time window;
- \`EXPLAIN ANALYZE\` plans;
- repeated query latency (p50/p95/p99);
- bulk load throughput;
- concurrent insert throughput and query latency;
- table data/index size and selected InnoDB status counters.

The current workflow uses ten measured repetitions per workload after a warm-up. These are experimental observations from GitHub-hosted virtual machines, not claims about production bank infrastructure. Record the runner image and MySQL patch version from the run logs.

## Important limitations

- IBM TabFormer is synthetic data; it is not a live payment-network trace.
- Query patterns are controlled screening workloads, not a validated fraud model.
- The benchmark uses one card ID and one MCC selected deterministically from the source ordering for repeatability.
- The exact duplicate-row count is not included in the first-pass audit.
- GitHub-hosted runner hardware is virtualised and may vary; conclusions must be limited to the observed environment.
- Results must not be described as real-world bank fraud-detection performance.

## Dataset provenance

IBM TabFormer repository: https://github.com/IBM/TabFormer  
Dataset access note: https://github.com/IBM/TabFormer/tree/main/data/credit_card  
Original paper: Padhi et al. (2021), *Tabular Transformers for Modeling Multivariate Time Series*, ICASSP 2021, DOI: 10.1109/ICASSP39728.2021.9414142.


Benchmark harness added in the `research/mysql-benchmark` branch. The workflow is also registered on the default branch so pushes to the research branch can execute it.
