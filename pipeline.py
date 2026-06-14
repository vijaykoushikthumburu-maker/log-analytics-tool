"""
pipeline.py
-----------
End-to-end pipeline:  generate sample logs (if missing) -> parse -> load to SQLite.

Run this once before launching the dashboard:
    python pipeline.py
"""

import os

import generate_sample_logs
import log_parser
import database


def run() -> None:
    # 1. Make sure we have logs to work with.
    if not os.path.exists(os.path.join("data", "app.log")):
        print("No log file found - generating sample logs...")
        generate_sample_logs.generate()

    # 2. Parse raw logs into structured records.
    print("Parsing logs...")
    records = log_parser.parse_directory("data", "*.log")
    print(f"  -> {len(records)} records parsed")

    # 3. Build the database and load the records.
    print("Loading into SQLite...")
    conn = database.get_connection()
    database.create_schema(conn)
    inserted = database.load_events(conn, records)
    print(f"  -> {inserted} rows inserted into {database.DB_PATH}")

    # 4. Quick sanity check.
    metrics = database.overview_metrics(conn)
    conn.close()
    print(
        f"Done. {metrics['total_events']} events, "
        f"{metrics['total_errors']} errors "
        f"({metrics['error_rate']}% error rate) across "
        f"{metrics['services']} services."
    )


if __name__ == "__main__":
    run()
