from commerce_one.core.db import connect, initialize_schema
from commerce_one.knowledge.local_library import (
    list_knowledge_layer_counts,
    sync_local_knowledge,
)


def test_sync_local_knowledge_indexes_operational_layers_idempotently(tmp_path):
    root = tmp_path / "知识库"
    sop_dir = root / "06-底层逻辑与SOP"
    skill_dir = root / "04-Skills"
    source_dir = root / "03-文稿"
    sop_dir.mkdir(parents=True)
    skill_dir.mkdir(parents=True)
    source_dir.mkdir(parents=True)

    (sop_dir / "SOP-06-数据诊断.md").write_text(
        """---
title: "数据诊断｜可复用SOP"
topic: "数据诊断"
status: "可复用SOP"
---
# 数据诊断

不能只看单项指标。
""",
        encoding="utf-8",
    )
    (skill_dir / "SK-14-链接日检.md").write_text(
        """---
title: "链接日检与异常诊断"
skill_id: "SK-14"
topic: "链接生命周期"
status: "规范化电商 Skill"
---
# 链接日检
        """,
        encoding="utf-8",
    )
    (skill_dir / "SK-14-链接日检 3.md").write_text(
        """---
title: "链接日检与异常诊断副本"
skill_id: "SK-14"
topic: "链接生命周期"
status: "规范化电商 Skill"
---
# 链接日检副本
""",
        encoding="utf-8",
    )
    (source_dir / "V001-原稿.md").write_text("# 原稿", encoding="utf-8")

    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        first = sync_local_knowledge(conn, root)
        second = sync_local_knowledge(conn, root)
        counts = list_knowledge_layer_counts(conn)
        rows = conn.execute(
            """
            select layer, title, topic, status, source_path
            from knowledge_documents
            order by layer
            """
        ).fetchall()

    assert first.indexed_count == 2
    assert second.indexed_count == 2
    assert counts == {"skill": 1, "sop": 1}
    rows_by_layer = {row["layer"]: row for row in rows}
    assert rows_by_layer["skill"]["source_path"].endswith("SK-14-链接日检.md")
    assert rows_by_layer["sop"]["topic"] == "数据诊断"
    assert rows_by_layer["sop"]["status"] == "可复用SOP"


def test_initialize_schema_creates_knowledge_documents_table(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    assert "knowledge_documents" in {row["name"] for row in rows}
