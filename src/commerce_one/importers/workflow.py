from dataclasses import dataclass
from pathlib import Path
from typing import Union

from commerce_one.core.db import connect, initialize_schema
from commerce_one.core.executor import TaskExecutor
from commerce_one.importers.delimited import ImportResult, import_delimited_text


PathLike = Union[str, Path]


@dataclass(frozen=True)
class FileImportWorkflowResult:
    task_id: int
    run_id: int
    import_result: ImportResult
    staged_count: int


def import_file_to_staging(
    *,
    db_path: PathLike,
    file_path: PathLike,
    data_kind: str,
) -> FileImportWorkflowResult:
    source_path = Path(file_path)
    text = source_path.read_text(encoding="utf-8-sig")

    with connect(db_path) as conn:
        initialize_schema(conn)
        executor = TaskExecutor(conn)
        task_id = executor.create_task(
            "file_import",
            {
                "source_name": source_path.name,
                "data_kind": data_kind,
            },
        )
        import_result_holder: dict[str, ImportResult] = {}

        def handler(_run):
            import_result = import_delimited_text(
                conn,
                source_name=source_path.name,
                text=text,
                data_kind=data_kind,
            )
            import_result_holder["result"] = import_result
            return {
                "source_name": source_path.name,
                "data_kind": data_kind,
                "row_count": import_result.row_count,
                "headers": import_result.headers,
            }

        run_id = executor.run_task(task_id, handler)
        import_result = import_result_holder["result"]
        staged_count = conn.execute(
            "select count(*) as count from staging_rows where source_name = ?",
            (source_path.name,),
        ).fetchone()["count"]

    return FileImportWorkflowResult(
        task_id=task_id,
        run_id=run_id,
        import_result=import_result,
        staged_count=int(staged_count),
    )
