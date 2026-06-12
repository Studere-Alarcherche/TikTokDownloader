import argparse
import json
from pathlib import Path

from commerce_one.core.db import connect, initialize_schema
from commerce_one.dashboard.summary import build_dashboard_summary
from commerce_one.importers.workflow import import_file_to_staging
from commerce_one.promotion.market import promote_market_rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="commerce-one")
    subparsers = parser.add_subparsers(dest="command", required=True)

    import_market = subparsers.add_parser(
        "import-market",
        help="Import a local market CSV/TSV file, promote valid rows, and write summary JSON.",
    )
    import_market.add_argument("--db", required=True, help="SQLite database path.")
    import_market.add_argument("--file", required=True, help="CSV/TSV file path.")
    import_market.add_argument("--summary", required=True, help="Output summary JSON path.")

    args = parser.parse_args(argv)
    if args.command == "import-market":
        return _import_market(args.db, args.file, args.summary)

    parser.error(f"unknown command {args.command}")
    return 2


def _import_market(db_path: str, file_path: str, summary_path: str) -> int:
    import_file_to_staging(
        db_path=db_path,
        file_path=file_path,
        data_kind="market",
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        promotion = promote_market_rows(conn, source_name=Path(file_path).name)
        summary = build_dashboard_summary(conn).as_dict()

    output_path = Path(summary_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"promoted={promotion.promoted_count} skipped={promotion.skipped_count}")
    print(f"summary={output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
