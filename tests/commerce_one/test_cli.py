import json
import os
import subprocess
import sys


def test_cli_import_market_writes_summary_json(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    csv_path = tmp_path / "market.csv"
    summary_path = tmp_path / "summary.json"
    csv_path.write_text(
        "商品标题,店铺名,展示价,销量,商品链接\n"
        "烧烤纸 42克 500张,纸品店,12.8,100+,https://example.com/a\n",
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "commerce_one.cli",
            "import-market",
            "--db",
            str(db_path),
            "--file",
            str(csv_path),
            "--summary",
            str(summary_path),
        ],
        check=False,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": "src"},
        text=True,
    )

    assert result.returncode == 0, result.stderr
    assert "promoted=1 skipped=0" in result.stdout
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["counts"]["staging_rows"] == 1
    assert summary["counts"]["product_snapshots"] == 1
    assert summary["recent_products"][0]["title"] == "烧烤纸 42克 500张"
