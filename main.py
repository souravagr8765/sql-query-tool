#!/usr/bin/env python3
"""
run_query.py — Run SQL queries on local or remote databases.

Supports:
  - PostgreSQL (local, Neon, Nhost, Supabase, etc.)
  - SQLite (local file)
  - MySQL / MariaDB

Usage:
  python run_query.py --conn "postgresql://user:pass@host/db" --sql "SELECT 1"
  python run_query.py --conn "postgresql://user:pass@host/db" --file query.sql
  python run_query.py --conn "sqlite:///local.db" --sql "SELECT * FROM users LIMIT 5"
  python run_query.py --conn "mysql+pymysql://user:pass@host/db" --file query.sql
  python run_query.py --conn "sqlite:///local.db" --sql "SELECT * FROM users" --output results.csv
"""

import argparse
import sys
import os

# ── Dependency check ────────────────────────────────────────────────────────

def require(package, install_name=None):
    import importlib
    try:
        importlib.import_module(package)
    except ImportError:
        name = install_name or package
        print(f"[!] Missing package '{name}'. Install it with:  pip install {name}")
        sys.exit(1)

require("sqlalchemy")

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError


# ── Helpers ──────────────────────────────────────────────────────────────────

def load_sql(args) -> str:
    """Return the SQL string from --sql or --file."""
    if args.sql and args.file:
        print("[!] Provide either --sql or --file, not both.")
        sys.exit(1)
    if not args.sql and not args.file:
        print("[!] Provide a query via --sql or --file.")
        sys.exit(1)

    if args.file:
        path = args.file
        if not os.path.isfile(path):
            print(f"[!] SQL file not found: {path}")
            sys.exit(1)
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    return args.sql


def build_engine(conn_str: str):
    """
    Create a SQLAlchemy engine from the connection string.

    Accepted formats:
      postgresql://user:pass@host:5432/dbname
      postgresql+psycopg2://...        (explicit driver)
      sqlite:///relative/path.db
      sqlite:////absolute/path.db
      mysql+pymysql://user:pass@host/dbname
    """
    # Auto-install missing drivers with a friendly hint
    if conn_str.startswith("postgresql") or conn_str.startswith("postgres://"):
        # Neon / Nhost often use sslmode=require
        if "sslmode" not in conn_str and not conn_str.startswith("sqlite"):
            conn_str = conn_str.rstrip("/")
            connector = "?sslmode=require" if "?" not in conn_str else "&sslmode=require"
            # Only append for clearly remote hosts
            if not any(h in conn_str for h in ["localhost", "127.0.0.1", "::1"]):
                conn_str += connector

        # Normalize postgres:// → postgresql://
        if conn_str.startswith("postgres://"):
            conn_str = "postgresql" + conn_str[8:]

        require("psycopg2", "psycopg2-binary")

    elif conn_str.startswith("mysql"):
        require("pymysql")

    connect_args = {}
    # For SQLite WAL mode compatibility
    if conn_str.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    try:
        engine = create_engine(conn_str, connect_args=connect_args)
        return engine
    except Exception as e:
        print(f"[!] Failed to create engine: {e}")
        sys.exit(1)


def run_query(engine, sql: str):
    """Execute the SQL and return (columns, rows) for SELECT, or row count for DML."""
    statements = [s.strip() for s in sql.split(";") if s.strip()]

    results = []
    with engine.connect() as conn:
        for stmt in statements:
            try:
                result = conn.execute(text(stmt))
                conn.commit()

                # SELECT-like: has cursor description
                if result.returns_rows:
                    cols = list(result.keys())
                    rows = result.fetchall()
                    results.append(("select", cols, rows))
                else:
                    results.append(("dml", result.rowcount, stmt))
            except SQLAlchemyError as e:
                print(f"\n[✗] Error running statement:\n  {stmt}\n  {e}")
                sys.exit(1)

    return results


def display_results(results):
    """Pretty-print query results to the terminal."""
    try:
        from tabulate import tabulate
        use_tabulate = True
    except ImportError:
        use_tabulate = False

    for item in results:
        if item[0] == "select":
            _, cols, rows = item
            print(f"\n{'─'*60}")
            print(f"  {len(rows)} row(s) returned")
            print(f"{'─'*60}")
            if use_tabulate:
                print(tabulate(rows, headers=cols, tablefmt="rounded_outline"))
            else:
                # Fallback: manual aligned table
                col_widths = [max(len(str(c)), max((len(str(r[i])) for r in rows), default=0))
                              for i, c in enumerate(cols)]
                header = "  ".join(str(c).ljust(w) for c, w in zip(cols, col_widths))
                print(header)
                print("  ".join("─" * w for w in col_widths))
                for row in rows:
                    print("  ".join(str(v).ljust(w) for v, w in zip(row, col_widths)))
        else:
            _, rowcount, stmt = item
            verb = stmt.split()[0].upper()
            print(f"\n[✓] {verb} — {rowcount} row(s) affected")


def save_csv(results, path: str):
    """Write SELECT results to a CSV file."""
    import csv
    written = 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        for item in results:
            if item[0] == "select":
                _, cols, rows = item
                writer = csv.writer(f)
                writer.writerow(cols)
                writer.writerows(rows)
                written += len(rows)
    print(f"\n[✓] {written} row(s) saved to {path}")


# ── CLI ───────────────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="Run SQL queries on local or remote databases.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--conn", "-c",
        required=True,
        help="Connection string, e.g. postgresql://user:pass@host/db or sqlite:///app.db",
    )
    parser.add_argument(
        "--sql", "-s",
        default=None,
        help="Raw SQL string to execute",
    )
    parser.add_argument(
        "--file", "-f",
        default=None,
        help="Path to a .sql file to execute",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Optional path to save SELECT results as CSV",
    )
    parser.add_argument(
        "--no-ssl",
        action="store_true",
        help="Disable auto SSL for remote PostgreSQL connections",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Prevent auto-SSL injection if --no-ssl is passed
    if args.no_ssl:
        os.environ["PGSSLMODE"] = "disable"

    sql = load_sql(args)
    print(f"[→] Connecting to database...")

    engine = build_engine(args.conn)

    print(f"[→] Running query...")
    results = run_query(engine, sql)

    display_results(results)

    if args.output:
        save_csv(results, args.output)


if __name__ == "__main__":
    main()