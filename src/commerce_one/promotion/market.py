import json
import sqlite3
from dataclasses import dataclass

from commerce_one.mapping.fields import suggest_mapping
from commerce_one.validation.staging import validate_staging_row


@dataclass(frozen=True)
class PromotionResult:
    promoted_count: int
    skipped_count: int


def promote_market_rows(conn: sqlite3.Connection, *, source_name: str) -> PromotionResult:
    rows = conn.execute(
        """
        select id, row_json
        from staging_rows
        where source_name = ? and data_kind = 'market'
        order by row_index
        """,
        (source_name,),
    ).fetchall()

    promoted_count = 0
    skipped_count = 0

    for staging_row in rows:
        row = json.loads(staging_row["row_json"])
        mapping = suggest_mapping(list(row.keys()), data_kind="market")
        validation = validate_staging_row(row, mapping=mapping, data_kind="market")
        if not validation.ok:
            skipped_count += 1
            continue

        mapped = _map_row(row, mapping.as_dict())
        conn.execute(
            """
            insert into product_snapshots (
              source_staging_row_id,
              title,
              shop_name,
              display_price,
              sales_text,
              product_url
            )
            values (?, ?, ?, ?, ?, ?)
            """,
            (
                staging_row["id"],
                mapped["title"],
                mapped.get("shop_name"),
                mapped["display_price"],
                mapped.get("sales_text"),
                mapped.get("product_url"),
            ),
        )
        promoted_count += 1

    conn.commit()
    return PromotionResult(
        promoted_count=promoted_count,
        skipped_count=skipped_count,
    )


def _map_row(row: dict[str, str], source_to_target: dict[str, str]) -> dict[str, str]:
    mapped: dict[str, str] = {}
    for source_header, value in row.items():
        target = source_to_target.get(source_header)
        if target:
            mapped[target] = value
    return mapped
