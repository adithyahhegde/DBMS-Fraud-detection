#!/usr/bin/env python3
"""Streaming audit for the IBM TabFormer credit-card CSV."""
import argparse, csv, json, collections, time
from datetime import datetime
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--out", default="audit.json")
    args = ap.parse_args()
    path = Path(args.csv)
    expected = ["User","Card","Year","Month","Day","Time","Amount","Use Chip","Merchant Name","Merchant City","Merchant State","Zip","MCC","Errors?","Is Fraud?"]
    counts = collections.Counter()
    blanks, errors, channels = collections.Counter(), collections.Counter(), collections.Counter()
    users, cards, pairs = set(), set(), set()
    amount_min = amount_max = None
    amount_sum = 0.0
    invalid_amount = invalid_timestamp = 0
    min_ts = max_ts = None
    started = time.time()
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        for n, row in enumerate(reader, start=1):
            counts["rows"] += 1
            for key, value in row.items():
                if value is None or not value.strip():
                    blanks[key or "<missing-column>"] += 1
            u, c = row.get("User","").strip(), row.get("Card","").strip()
            users.add(u); cards.add(c); pairs.add((u,c))
            fraud = row.get("Is Fraud?","").strip().lower()
            if fraud == "yes": counts["fraud_yes"] += 1
            elif fraud == "no": counts["fraud_no"] += 1
            else: counts["fraud_other"] += 1
            errors[row.get("Errors?","").strip() or "<blank>"] += 1
            channels[row.get("Use Chip","").strip() or "<blank>"] += 1
            try:
                amount = float(row.get("Amount","").replace("$","").replace(",","").strip())
                amount_min = amount if amount_min is None else min(amount_min, amount)
                amount_max = amount if amount_max is None else max(amount_max, amount)
                amount_sum += amount
            except Exception:
                invalid_amount += 1
            try:
                ts = datetime.strptime(f'{row["Year"]}-{row["Month"]}-{row["Day"]} {row["Time"]}', "%Y-%m-%d %H:%M")
                min_ts = ts if min_ts is None else min(min_ts, ts)
                max_ts = ts if max_ts is None else max(max_ts, ts)
            except Exception:
                invalid_timestamp += 1
            if n % 2_000_000 == 0:
                print(f"audited {n:,} rows", flush=True)
    fraud_total = counts["fraud_yes"] + counts["fraud_no"]
    result = {
        "source_file": path.name, "file_size_bytes": path.stat().st_size,
        "header": header, "expected_header_from_ibm_preprocessor": expected,
        "header_matches_preprocessor_expected_names": header == expected,
        "column_count": len(header), "row_count": counts["rows"],
        "fraud_yes": counts["fraud_yes"], "fraud_no": counts["fraud_no"],
        "fraud_other_or_blank": counts["fraud_other"],
        "fraud_prevalence_percent_of_yes_no_labels": (100.0 * counts["fraud_yes"] / fraud_total) if fraud_total else None,
        "distinct_users": len(users), "distinct_cards": len(cards),
        "distinct_user_card_pairs": len(pairs), "blank_counts_by_column": dict(blanks),
        "error_value_counts": dict(errors), "channel_value_counts": dict(channels),
        "invalid_amount_rows": invalid_amount, "amount_min": amount_min, "amount_max": amount_max,
        "amount_mean": (amount_sum / counts["rows"]) if counts["rows"] else None,
        "invalid_timestamp_rows": invalid_timestamp,
        "timestamp_min": min_ts.isoformat(sep=" ") if min_ts else None,
        "timestamp_max": max_ts.isoformat(sep=" ") if max_ts else None,
        "exact_duplicate_rows": "not measured by this first-pass audit",
        "elapsed_seconds": round(time.time() - started, 2)
    }
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
if __name__ == "__main__":
    main()
