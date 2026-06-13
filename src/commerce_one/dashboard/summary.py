import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class DashboardSummary:
    counts: dict[str, int]
    recent_products: list[dict[str, str | None]]

    def as_dict(self) -> dict[str, object]:
        return {
            "counts": self.counts,
            "recent_products": self.recent_products,
        }


def build_dashboard_summary(conn: sqlite3.Connection) -> DashboardSummary:
    counts = {
        "tasks": _count(conn, "tasks"),
        "runs": _count(conn, "runs"),
        "events": _count(conn, "events"),
        "staging_rows": _count(conn, "staging_rows"),
        "product_snapshots": _count(conn, "product_snapshots"),
        "backend_metrics": _count(conn, "backend_metrics"),
        "sku_snapshots": _count(conn, "sku_snapshots"),
    }
    recent_products = [
        {
            "title": row["title"],
            "shop_name": row["shop_name"],
            "display_price": row["display_price"],
            "sales_text": row["sales_text"],
        }
        for row in conn.execute(
            """
            select title, shop_name, display_price, sales_text
            from product_snapshots
            order by id desc
            limit 10
            """
        ).fetchall()
    ]
    return DashboardSummary(counts=counts, recent_products=recent_products)


def _count(conn: sqlite3.Connection, table_name: str) -> int:
    row = conn.execute(f"select count(*) as count from {table_name}").fetchone()
    return int(row["count"])
