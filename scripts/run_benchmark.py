#!/usr/bin/env python3
"""Run one MySQL 8.4 configuration against IBM TabFormer."""
import argparse, csv, json, statistics, threading, time
from datetime import timedelta
from pathlib import Path
import mysql.connector

PARTITIONS = ["PARTITION p_pre2000 VALUES LESS THAN (2000)"] + [
    f"PARTITION p{y} VALUES LESS THAN ({y+1})" for y in range(2000, 2031)
] + ["PARTITION pmax VALUES LESS THAN MAXVALUE"]

def connect(a):
    return mysql.connector.connect(host=a.host, port=a.port, user=a.user,
        password=a.password, database=a.database, autocommit=False,
        allow_local_infile=True, connection_timeout=30)

def ddl(table, indexed, partitioned):
    secondary = ", KEY idx_user_card_time (user_id, card_id, txn_timestamp)" if indexed else ""
    partition = ""
    if partitioned:
        partition = "\nPARTITION BY RANGE (YEAR(txn_timestamp)) (\n  " + ",\n  ".join(PARTITIONS) + "\n)"
    return f"""
    CREATE TABLE {table} (
      source_row_no BIGINT UNSIGNED NOT NULL,
      user_id INT UNSIGNED NOT NULL,
      card_id INT UNSIGNED NOT NULL,
      txn_timestamp DATETIME NOT NULL,
      amount DECIMAL(12,2) NOT NULL,
      use_chip VARCHAR(64) NOT NULL,
      merchant_name BIGINT NULL,
      merchant_city VARCHAR(128) NULL,
      merchant_state VARCHAR(32) NULL,
      zip_code INT UNSIGNED NULL,
      mcc SMALLINT UNSIGNED NULL,
      error_code VARCHAR(512) NULL,
      is_fraud TINYINT UNSIGNED NULL,
      PRIMARY KEY (source_row_no, txn_timestamp){secondary}
    ) ENGINE=InnoDB ROW_FORMAT=DYNAMIC
    {partition}
    """

def run_load(conn, table, csv_path):
    cur = conn.cursor()
    # MySQL 8.4 disables LOCAL INFILE by default; enable it explicitly for this isolated benchmark service.
    cur.execute("SET GLOBAL local_infile = ON")
    cur.execute("SET @row_no = 0")
    p = str(Path(csv_path).resolve()).replace("\\", "\\\\").replace("'", "\\'")
    sql = f"""
    LOAD DATA LOCAL INFILE '{p}'
    INTO TABLE {table}
    CHARACTER SET utf8mb4
    FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' ESCAPED BY '"'
    LINES TERMINATED BY '\\n'
    IGNORE 1 LINES
    (@u,@c,@y,@m,@d,@t,@amt,@chip,@merchant,@city,@state,@zip,@mcc,@err,@fraud)
    SET
      source_row_no = (@row_no := @row_no + 1),
      user_id = CAST(@u AS UNSIGNED),
      card_id = CAST(@c AS UNSIGNED),
      txn_timestamp = STR_TO_DATE(CONCAT(@y,'-',LPAD(@m,2,'0'),'-',LPAD(@d,2,'0'),' ',@t),'%Y-%m-%d %H:%i'),
      amount = CAST(REPLACE(REPLACE(@amt,'$',''),',','') AS DECIMAL(12,2)),
      use_chip = @chip,
      merchant_name = CAST(NULLIF(@merchant,'') AS SIGNED),
      merchant_city = NULLIF(@city,''),
      merchant_state = NULLIF(@state,''),
      zip_code = CAST(NULLIF(@zip,'') AS UNSIGNED),
      mcc = CAST(NULLIF(@mcc,'') AS UNSIGNED),
      error_code = NULLIF(@err,''),
      is_fraud = CASE LOWER(TRIM(@fraud)) WHEN 'yes' THEN 1 WHEN 'no' THEN 0 ELSE NULL END
    """
    started = time.perf_counter()
    cur.execute(sql); conn.commit()
    elapsed = time.perf_counter() - started
    cur.execute(f"SELECT COUNT(*), MIN(txn_timestamp), MAX(txn_timestamp) FROM {table}")
    count, min_ts, max_ts = cur.fetchone()
    cur.close()
    return elapsed, count, min_ts, max_ts

def query_definitions(table, user_id, card_id, mcc, start_30, start_7, end):
    return {
        "card_velocity_30d": (f"SELECT COUNT(*) FROM {table} WHERE user_id=%s AND card_id=%s AND txn_timestamp >= %s AND txn_timestamp < %s", (user_id, card_id, start_30, end)),
        "high_amount_7d": (f"SELECT COUNT(*) FROM {table} WHERE amount >= %s AND txn_timestamp >= %s AND txn_timestamp < %s", (500.00, start_7, end)),
        "mcc_activity_30d": (f"SELECT COUNT(*) FROM {table} WHERE mcc=%s AND txn_timestamp >= %s AND txn_timestamp < %s", (mcc, start_30, end))
    }

def timed_query(conn, sql, params):
    cur = conn.cursor()
    t0 = time.perf_counter(); cur.execute(sql, params); cur.fetchone()
    ms = (time.perf_counter() - t0) * 1000
    cur.close()
    return ms

def percentile(values, q):
    vals = sorted(values)
    if not vals: return None
    if len(vals) == 1: return vals[0]
    pos = (len(vals)-1)*q; lo = int(pos); hi = min(lo+1, len(vals)-1)
    return vals[lo] + (vals[hi]-vals[lo])*(pos-lo)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--config", required=True, choices=["baseline","indexed","partitioned","combined"])
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=3306)
    ap.add_argument("--user", default="root"); ap.add_argument("--password", default="root")
    ap.add_argument("--database", default="fraud_bench"); ap.add_argument("--out", default="results")
    ap.add_argument("--repeats", type=int, default=10)
    args = ap.parse_args()
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    table = "transactions"
    indexed = args.config in ("indexed","combined")
    partitioned = args.config in ("partitioned","combined")
    conn = connect(args); cur = conn.cursor()
    cur.execute(f"DROP TABLE IF EXISTS {table}"); cur.execute(ddl(table,indexed,partitioned)); conn.commit(); cur.close()
    load_s, row_count, min_ts, max_ts = run_load(conn,table,args.csv)
    cur = conn.cursor(); cur.execute(f"ANALYZE TABLE {table}"); cur.fetchall()
    cur.execute(f"SELECT user_id, card_id FROM {table} ORDER BY source_row_no LIMIT 1"); user_id, card_id = cur.fetchone()
    cur.execute(f"SELECT mcc FROM {table} WHERE mcc IS NOT NULL ORDER BY source_row_no LIMIT 1")
    mcc_row = cur.fetchone(); mcc = mcc_row[0] if mcc_row else 5411
    cur.execute("SHOW GLOBAL STATUS WHERE Variable_name IN ('Innodb_buffer_pool_reads','Innodb_rows_read','Handler_read_rnd_next')")
    status_before = {k:int(v) for k,v in cur.fetchall()}
    cur.execute(f"SHOW TABLE STATUS LIKE '{table}'"); st = cur.fetchone()
    data_length = int(st[6] or 0) if st else None
    index_length = int(st[8] or 0) if st else None
    cur.close()
    end = max_ts + timedelta(seconds=1); start_30 = max_ts - timedelta(days=30); start_7 = max_ts - timedelta(days=7)
    queries = query_definitions(table,user_id,card_id,mcc,start_30,start_7,end)
    latency_rows = []
    for name,(sql,params) in queries.items():
        timed_query(conn,sql,params)
        for run in range(1,args.repeats+1):
            latency_rows.append({"config":args.config,"workload":name,"run":run,"latency_ms":timed_query(conn,sql,params)})
    explain = {}
    for name,(sql,params) in queries.items():
        cur=conn.cursor(); cur.execute("EXPLAIN ANALYZE "+sql,params); explain[name]=str(cur.fetchone()[0]); cur.close()
    cur=conn.cursor(); cur.execute("DROP TABLE IF EXISTS benchmark_stage")
    cur.execute(f"CREATE TABLE benchmark_stage LIKE {table}")
    cur.execute(f"INSERT INTO benchmark_stage SELECT * FROM {table} ORDER BY source_row_no LIMIT 50000")
    conn.commit(); cur.close()
    writer_result={}; writer_error=[]; writer_timing={}
    def writer():
        wc=None
        try:
            wc=connect(args); wcur=wc.cursor()
            writer_timing["start_ns"]=time.perf_counter_ns()
            wcur.execute(f"""INSERT INTO {table}
              SELECT source_row_no + 100000000000, user_id, card_id, txn_timestamp, amount,
                     use_chip, merchant_name, merchant_city, merchant_state, zip_code, mcc,
                     error_code, is_fraud FROM benchmark_stage""")
            wc.commit()
            writer_timing["end_ns"]=time.perf_counter_ns()
            elapsed=(writer_timing["end_ns"]-writer_timing["start_ns"])/1_000_000_000
            writer_result.update({"rows":wcur.rowcount,"elapsed_seconds":elapsed,
                                  "rows_per_second":wcur.rowcount/elapsed if elapsed else None})
            wcur.close(); wc.close()
        except Exception as e:
            writer_timing["end_ns"]=time.perf_counter_ns()
            writer_error.append(str(e))
            if wc is not None: wc.close()
    th=threading.Thread(target=writer); th.start(); concurrent_latencies=[]
    while th.is_alive():
        for name,(sql,params) in queries.items():
            query_start_ns=time.perf_counter_ns()
            latency=timed_query(conn,sql,params)
            query_end_ns=time.perf_counter_ns()
            concurrent_latencies.append({"config":args.config,"workload":name,"latency_ms":latency,
                "query_start_ns":query_start_ns,"query_end_ns":query_end_ns})
        th.join(timeout=0.2)
    th.join()
    writer_start_ns=writer_timing.get("start_ns")
    writer_end_ns=writer_timing.get("end_ns")
    for sample in concurrent_latencies:
        sample["writer_start_ns"]=writer_start_ns
        sample["writer_end_ns"]=writer_end_ns
        sample["writer_overlap"]=(writer_start_ns is not None and writer_end_ns is not None and
            sample["query_start_ns"] < writer_end_ns and sample["query_end_ns"] > writer_start_ns)
    cur=conn.cursor(); cur.execute("DROP TABLE IF EXISTS benchmark_stage")
    cur.execute("SHOW GLOBAL STATUS WHERE Variable_name IN ('Innodb_buffer_pool_reads','Innodb_rows_read','Handler_read_rnd_next')")
    status_after={k:int(v) for k,v in cur.fetchall()}
    cur.execute(f"SELECT COUNT(*) FROM {table}"); final_count=cur.fetchone()[0]; cur.close(); conn.close()
    summaries=[]
    for name in queries:
        vals=[r["latency_ms"] for r in latency_rows if r["workload"]==name]
        summaries.append({"config":args.config,"workload":name,"n":len(vals),
          "p50_ms":percentile(vals,.50),"p95_ms":percentile(vals,.95),"p99_ms":percentile(vals,.99),
          "mean_ms":statistics.mean(vals)})
    concurrent_summary={}
    for name in queries:
        rows=[r for r in concurrent_latencies if r["workload"]==name]
        vals=[r["latency_ms"] for r in rows]
        overlap_vals=[r["latency_ms"] for r in rows if r["writer_overlap"]]
        concurrent_summary[name]={"sample_n":len(vals),"overlap_n":len(overlap_vals),
          "overlap_pct":(100*len(overlap_vals)/len(vals)) if vals else None,
          "all_sample_p50_ms":percentile(vals,.50),"all_sample_p95_ms":percentile(vals,.95),
          "overlap_p50_ms":percentile(overlap_vals,.50),"overlap_p95_ms":percentile(overlap_vals,.95)}
    result={"config":args.config,"rows_loaded":row_count,"final_rows_after_concurrent_insert":final_count,
      "min_timestamp":str(min_ts),"max_timestamp":str(max_ts),"load_seconds":load_s,
      "load_rows_per_second":row_count/load_s if load_s else None,"user_id_used":user_id,"card_id_used":card_id,"mcc_used":mcc,
      "repeats_per_workload":args.repeats,"table_data_length_bytes":data_length,
      "table_index_length_bytes":index_length,"query_summary":summaries,
      "concurrent_query_summary":concurrent_summary,"writer_timing_ns":writer_timing,"concurrent_insert":writer_result,
      "concurrent_insert_error":writer_error,"innodb_status_before":status_before,"innodb_status_after":status_after}
    c2=connect(args); c2cur=c2.cursor(); c2cur.execute("SELECT VERSION()"); result["mysql_version"]=c2cur.fetchone()[0]; c2cur.close(); c2.close()
    (out/"summary.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    with (out/"latencies.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["config","workload","run","latency_ms"]); w.writeheader(); w.writerows(latency_rows)
    with (out/"concurrent_latencies.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["config","workload","latency_ms","query_start_ns","query_end_ns","writer_start_ns","writer_end_ns","writer_overlap"]); w.writeheader(); w.writerows(concurrent_latencies)
    (out/"explain_analyze.txt").write_text("\n\n".join(f"## {k}\n{v}" for k,v in explain.items()),encoding="utf-8")
    print(json.dumps(result,indent=2))
if __name__ == "__main__": main()
