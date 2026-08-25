"""Runs the whole project end to end: data, database, charts, exports, commentary.

    python run_pipeline.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
os.chdir(PROJECT_ROOT)

import analysis  # noqa: E402
import build_database  # noqa: E402
import charts  # noqa: E402
import export_powerbi  # noqa: E402
import generate_data  # noqa: E402


def main() -> None:
    print("1/5  generating budget and actuals")
    generate_data.main()

    print("\n2/5  building the database")
    build_database.build()

    print("\n3/5  drawing charts")
    charts.build_all()

    print("\n4/5  exporting the Power BI model")
    export_powerbi.export()

    print("\n5/5  writing the variance commentary")
    analysis.main()


if __name__ == "__main__":
    main()
