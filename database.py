"""
database.py
-----------
Handles the SQLite database: schema creation, loading parsed records, and all
the analytical SQL queries used by the dashboard.

SQLite is used so the project runs anywhere with zero setup. The SQL below
(joins, GROUP BY, CTEs and window functions) is standard and also runs on
MySQL 8+ with only minor date-function changes (noted in comments).
"""

import sqlite3
import pandas as pd

DB_PATH = "logs.db"

# A small reference table so we can demonstrate a JOIN: each service is owned
# by a team and has a criticality tier.
SERVICE_METADATA = [
    ("order-service",     "Commerce",       "High"),
    ("payment-service",   "Payments",       "Critical"),
    ("auth-service",      "Identity",       "High"),
    ("inventory-service", "Supply Chain",   "Medium"),
    ("batch-job",         "Data Platform",  "Medium"),
]


def get_connection(db_path: str = DB_PATH):
    return sqlite3.connect(db_path)


def create_schema(conn) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS log_events;
        DROP TABLE IF EXISTS services;

        CREATE TABLE services (
            service_name TEXT PRIMARY KEY,
            team         TEXT,
            criticality  TEXT
        );

        CREATE TABLE log_events (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            level     TEXT NOT NULL,
            service   TEXT NOT NULL,
            message   TEXT,
            signature TEXT
        );
        """
    )
    cur.executemany(
        "INSERT INTO services (service_name, team, criticality) VALUES (?, ?, ?)",
        SERVICE_METADATA,
    )
    conn.commit()


def load_events(conn, records) -> int:
    """Bulk-insert parsed log records. Returns the number of rows inserted."""
    rows = [
        (r["timestamp"], r["level"], r["service"], r["message"], r["signature"])
        for r in records
    ]
    conn.executemany(
        "INSERT INTO log_events (timestamp, level, service, message, signature) "
        "VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return len(rows)


# ----------------------------------------------------------------------------
# Analytical queries — each returns a pandas DataFrame.
# ----------------------------------------------------------------------------

def severity_breakdown(conn) -> pd.DataFrame:
    """Count of events per severity level."""
    return pd.read_sql_query(
        """
        SELECT level, COUNT(*) AS event_count
        FROM   log_events
        GROUP  BY level
        ORDER  BY event_count DESC
        """,
        conn,
    )


def errors_by_service(conn) -> pd.DataFrame:
    """Error/critical counts per service."""
    return pd.read_sql_query(
        """
        SELECT service, COUNT(*) AS error_count
        FROM   log_events
        WHERE  level IN ('ERROR', 'CRITICAL')
        GROUP  BY service
        ORDER  BY error_count DESC
        """,
        conn,
    )


def errors_by_team(conn) -> pd.DataFrame:
    """JOIN log_events to the services reference table to roll errors up by team."""
    return pd.read_sql_query(
        """
        SELECT   s.team,
                 s.criticality,
                 COUNT(*) AS error_count
        FROM     log_events e
        JOIN     services   s ON e.service = s.service_name
        WHERE    e.level IN ('ERROR', 'CRITICAL')
        GROUP BY s.team, s.criticality
        ORDER BY error_count DESC
        """,
        conn,
    )


def top_error_signatures(conn, limit: int = 10) -> pd.DataFrame:
    """
    Most frequent recurring errors, using a CTE.
    'signature' groups messages that differ only by numbers.
    """
    return pd.read_sql_query(
        f"""
        WITH error_events AS (
            SELECT signature, service
            FROM   log_events
            WHERE  level IN ('ERROR', 'CRITICAL')
        )
        SELECT   signature        AS error_signature,
                 COUNT(*)         AS occurrences,
                 COUNT(DISTINCT service) AS services_affected
        FROM     error_events
        GROUP BY signature
        ORDER BY occurrences DESC
        LIMIT    {int(limit)}
        """,
        conn,
    )


def hourly_trend(conn) -> pd.DataFrame:
    """
    Event volume per hour, split into errors vs all events.
    SQLite uses strftime(); on MySQL use DATE_FORMAT(timestamp, '%Y-%m-%d %H:00').
    """
    return pd.read_sql_query(
        """
        SELECT strftime('%Y-%m-%d %H:00', timestamp) AS hour_bucket,
               COUNT(*)                              AS total_events,
               SUM(CASE WHEN level IN ('ERROR', 'CRITICAL') THEN 1 ELSE 0 END)
                                                     AS error_events
        FROM   log_events
        GROUP  BY hour_bucket
        ORDER  BY hour_bucket
        """,
        conn,
    )


def peak_failure_windows(conn, limit: int = 5) -> pd.DataFrame:
    """
    Rank the worst hours by error volume using a WINDOW function (RANK)
    inside a CTE. Highlights when incidents cluster.
    """
    return pd.read_sql_query(
        f"""
        WITH hourly_errors AS (
            SELECT strftime('%Y-%m-%d %H:00', timestamp) AS hour_bucket,
                   COUNT(*) AS error_count
            FROM   log_events
            WHERE  level IN ('ERROR', 'CRITICAL')
            GROUP  BY hour_bucket
        )
        SELECT hour_bucket,
               error_count,
               RANK() OVER (ORDER BY error_count DESC) AS severity_rank
        FROM   hourly_errors
        ORDER  BY error_count DESC
        LIMIT  {int(limit)}
        """,
        conn,
    )


def overview_metrics(conn) -> dict:
    """Headline numbers for the dashboard KPI cards."""
    df = pd.read_sql_query(
        """
        SELECT
            COUNT(*)                                                   AS total_events,
            SUM(CASE WHEN level IN ('ERROR','CRITICAL') THEN 1 ELSE 0 END) AS total_errors,
            COUNT(DISTINCT service)                                    AS services
        FROM log_events
        """,
        conn,
    )
    row = df.iloc[0]
    total = int(row["total_events"]) or 1
    return {
        "total_events": int(row["total_events"]),
        "total_errors": int(row["total_errors"]),
        "services": int(row["services"]),
        "error_rate": round(100 * int(row["total_errors"]) / total, 1),
    }
