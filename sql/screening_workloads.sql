-- Screening workload templates.
-- Bind the question-mark parameters through a prepared statement.
-- Is Fraud? / is_fraud is intentionally absent from all online screening predicates.

-- W1: Card velocity for a user-card pair in a recent time window.
-- Card is not globally unique in the audited source data.
SELECT COUNT(*)
FROM transactions
WHERE user_id = ?
  AND card_id = ?
  AND txn_timestamp >= ?
  AND txn_timestamp < ?;

-- W2: High-amount activity in a recent time window.
SELECT COUNT(*)
FROM transactions
WHERE amount >= ?
  AND txn_timestamp >= ?
  AND txn_timestamp < ?;

-- W3: Merchant-category activity in a recent time window.
SELECT COUNT(*)
FROM transactions
WHERE mcc = ?
  AND txn_timestamp >= ?
  AND txn_timestamp < ?;

-- Use EXPLAIN ANALYZE on each exact prepared query in the benchmark runner.
