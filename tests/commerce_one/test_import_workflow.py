from commerce_one.importers.workflow import import_file_to_staging


def test_import_file_to_staging_records_task_run_and_rows(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    csv_path = tmp_path / "backend.csv"
    csv_path.write_text("日期,曝光,点击,GMV\n2026-06-12,1000,50,300\n", encoding="utf-8")

    result = import_file_to_staging(
        db_path=db_path,
        file_path=csv_path,
        data_kind="backend",
    )

    assert result.import_result.row_count == 1
    assert result.import_result.headers == ["日期", "曝光", "点击", "GMV"]
    assert result.task_id == 1
    assert result.run_id == 1
    assert result.staged_count == 1
