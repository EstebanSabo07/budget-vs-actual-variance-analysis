"""Builds the DuckDB database by running every SQL model in order."""

from __future__ import annotations

from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_ROOT / "sql"
DB_PATH = PROJECT_ROOT / "fpa.duckdb"


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Opens the project database. Paths inside the SQL files are relative to
    the project root, so the working directory is set there as well."""
    connection = duckdb.connect(str(DB_PATH), read_only=read_only)
    connection.execute(f"SET file_search_path = '{PROJECT_ROOT}'")
    return connection


def build() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    models = sorted(SQL_DIR.glob("*.sql"))
    if not models:
        raise FileNotFoundError(f"no SQL models found in {SQL_DIR}")

    connection = duckdb.connect(str(DB_PATH))
    for model in models:
        connection.execute(model.read_text(encoding="utf-8"))
        print(f"  ran {model.name}")
    connection.close()
    print(f"  database written to {DB_PATH.name}")


if __name__ == "__main__":
    import os

    os.chdir(PROJECT_ROOT)
    build()
