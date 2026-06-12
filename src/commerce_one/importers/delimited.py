import csv
import json
import sqlite3
from dataclasses import dataclass
from io import StringIO


@dataclass(frozen=True)
class ImportResult:
    headers: list[str]
    row_count: int
    data_kind: str


def import_delimited_text(
    conn: sqlite3.Connection,
    *,
    source_name: str,
    text: str,
    data_kind: str,
) -> ImportResult:
    delimiter = _detect_delimiter(text)
    reader = csv.DictReader(StringIO(text), delimiter=delimiter)
    headers = list(reader.fieldnames or [])
    row_count = 0

    for index, row in enumerate(reader, start=1):
        clean_row = {header: row.get(header, "") for header in headers}
        conn.execute(
            """
            insert into staging_rows (source_name, data_kind, row_index, row_json)
            values (?, ?, ?, ?)
            """,
            (source_name, data_kind, index, _json(clean_row)),
        )
        row_count += 1

    conn.commit()
    return ImportResult(headers=headers, row_count=row_count, data_kind=data_kind)


def _detect_delimiter(text: str) -> str:
    first_line = next((line for line in text.splitlines() if line.strip()), "")
    return "\t" if first_line.count("\t") > first_line.count(",") else ","


def _json(value: dict[str, str]) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
