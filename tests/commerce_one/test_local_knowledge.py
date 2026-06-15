import json

import pytest

from commerce_one.core.db import connect, initialize_schema
from commerce_one.knowledge.local_library import (
    get_knowledge_health,
    list_knowledge_layer_counts,
    list_recent_knowledge_index_runs,
    sync_local_knowledge,
)
from commerce_one.knowledge.retrieval import retrieve_knowledge


def _write_strict_ai_knowledge(root):
    for dirname in (
        "00_core",
        "01_router",
        "02_concepts",
        "03_rules",
        "04_skills",
        "06_packs",
    ):
        (root / dirname).mkdir(parents=True)
    broad_terms = (
        "链接不动 改SKU 曝光 花费 下降 衰败 投产 放量 点击率 转化率 "
        "订单 亏损 竞品 降价 主图 SKU 最近动作"
    )
    (root / "00_core" / "database-core.yaml").write_text(
        "---\ndatabase_core:\n  id: pdd-ai-first-judgement-core\n",
        encoding="utf-8",
    )
    (root / "01_router" / "router-index.yaml").write_text(
        f"---\nrouters:\n- id: all_routes\n  query_triggers: [{broad_terms}]\n",
        encoding="utf-8",
    )
    (root / "02_concepts" / "metric-index.yaml").write_text(
        f"---\nmetrics:\n- id: linked_metrics\n  definition: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "03_rules" / "action-guards.yaml").write_text(
        f"---\nguards:\n- id: all_guards\n  rule: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "03_rules" / "rule-index.yaml").write_text(
        f"---\nrules:\n- id: all_rules\n  rule: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "04_skills" / "pdd-link-diagnosis.skill.yaml").write_text(
        f"""---
skill:
  id: pdd-link-diagnosis
  name: 拼多多链接诊断
  scenario: link_diagnosis
query_terms:
- {broad_terms}
""",
        encoding="utf-8",
    )
    (root / "06_packs" / "link-diagnosis.pack.yaml").write_text(
        f"""---
pack:
  id: link-diagnosis
  scenario: 拼多多链接诊断
query_terms:
- {broad_terms}
""",
        encoding="utf-8",
    )


def test_strict_acceptance_stores_five_passed_case_records(tmp_path):
    root = tmp_path / "AI经营判断核心"
    _write_strict_ai_knowledge(root)

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        sync_local_knowledge(conn, root, require_acceptance=True)
        row = conn.execute(
            """
            select acceptance_json
            from knowledge_index_runs
            where status = 'active'
            order by created_at desc, id desc
            limit 1
            """
        ).fetchone()

    payload = json.loads(row["acceptance_json"])
    assert len(payload["cases"]) == 5
    assert {case["status"] for case in payload["cases"]} == {"passed"}
    assert {case["diagnosis_rule_id"] for case in payload["cases"]} == {
        "D-00",
        "D-01",
        "D-02",
        "D-03",
        "D-04",
    }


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
    assert "knowledge_index_runs" in {row["name"] for row in rows}


def test_initialize_schema_adds_adapter_audit_columns_to_existing_run_table(
    tmp_path,
):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        conn.execute(
            """
            create table knowledge_index_runs (
              id text primary key,
              source_root text not null,
              source_format text not null,
              status text not null,
              document_count integer not null default 0,
              layer_counts_json text not null default '{}',
              acceptance_json text not null default '{}',
              error_message text not null default '',
              created_at text not null default current_timestamp,
              activated_at text
            )
            """
        )
        conn.commit()

        initialize_schema(conn)
        columns = {
            row["name"]: row
            for row in conn.execute("pragma table_info(knowledge_index_runs)")
        }

    assert columns["adapter_id"]["dflt_value"] == "'legacy'"
    assert columns["manifest_origin"]["dflt_value"] == "'built_in'"


def test_get_knowledge_health_reports_latest_active_run_and_index_counts(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_index_runs (
              id, source_root, source_format, adapter_id, manifest_origin,
              status, document_count, acceptance_json, activated_at
            ) values (
              'kir_active', '/knowledge/current', 'ai_judgment_yaml_v1',
              'pdd-ai-judgment-yaml-v1', 'built_in', 'active', 829,
              '{"errors": [], "cases": [{"case_id": "heldout-one",
                "title": "案例一", "status": "passed",
                "expected_rule_id": "D-01", "diagnosis_rule_id": "D-01",
                "errors": [], "retrieved_layers": ["guard", "skill"]}]}',
              current_timestamp
            )
            """
        )
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at, index_slot, index_run_id
            ) values
              ('active', 'skill', '活动知识', '有效内容', '/knowledge/active',
               'active', 0, 'active', 'kir_active'),
              ('candidate', 'skill', '候选知识', '候选内容', '/knowledge/candidate',
               'candidate', 0, 'candidate', 'kir_candidate')
            """
        )
        conn.commit()

        health = get_knowledge_health(
            conn,
            source_root="/knowledge/current",
            acceptance_total_count=5,
        )

    assert health.status == "active"
    assert health.adapter_id == "pdd-ai-judgment-yaml-v1"
    assert health.manifest_origin == "built_in"
    assert health.active_count == 1
    assert health.candidate_count == 1
    assert health.acceptance_passed is True
    assert health.acceptance_passed_count == 5
    assert health.acceptance_total_count == 5
    assert len(health.acceptance_cases) == 1
    assert health.acceptance_cases[0].case_id == "heldout-one"
    assert health.acceptance_cases[0].status == "passed"


def test_get_knowledge_health_reports_latest_rejected_run(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_index_runs (
              id, source_root, source_format, adapter_id, manifest_origin,
              status, document_count, acceptance_json, error_message
            ) values (
              'kir_rejected', '/knowledge/current', 'ai_judgment_yaml_v2',
              'custom-v2', 'external', 'rejected', 4,
              '{"errors": ["missing guard"]}', 'missing guard'
            )
            """
        )
        conn.commit()

        health = get_knowledge_health(
            conn,
            source_root="/knowledge/current",
            acceptance_total_count=5,
        )

    assert health.status == "rejected"
    assert health.acceptance_passed is False
    assert health.acceptance_passed_count == 0
    assert health.error_message == "missing guard"


def test_list_recent_knowledge_index_runs_summarizes_upgrade_history(tmp_path):
    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_index_runs (
              id, source_root, source_format, adapter_id, manifest_origin,
              status, document_count, layer_counts_json, acceptance_json,
              error_message, created_at, activated_at
            ) values (
              'kir_active', '/knowledge/current', 'ai_judgment_yaml_v1',
              'pdd-ai-judgment-yaml-v1', 'built_in', 'active', 829,
              '{"guard": 14, "skill": 18}',
              '{"errors": [], "cases": [{"status": "passed"}, {"status": "passed"}]}',
              '', '2026-06-15 10:00:00', '2026-06-15 10:01:00'
            )
            """
        )
        conn.execute(
            """
            insert into knowledge_index_runs (
              id, source_root, source_format, adapter_id, manifest_origin,
              status, document_count, layer_counts_json, acceptance_json,
              error_message, created_at
            ) values (
              'kir_rejected', '/knowledge/current', 'ai_judgment_yaml_v2',
              'custom-v2', 'external', 'rejected', 4,
              '{"router": 2}',
              '{"errors": ["missing guard"], "cases": [{"status": "not_run"}]}',
              'missing guard', '2026-06-15 11:00:00'
            )
            """
        )
        conn.commit()

        runs = list_recent_knowledge_index_runs(
            conn,
            source_root="/knowledge/current",
        )

    assert [run.run_id for run in runs] == ["kir_rejected", "kir_active"]
    assert runs[0].status == "rejected"
    assert runs[0].acceptance_passed_count == 0
    assert runs[0].acceptance_total_count == 1
    assert runs[0].error_message == "missing guard"
    assert runs[1].status == "active"
    assert runs[1].acceptance_passed_count == 2
    assert runs[1].acceptance_total_count == 2
    assert runs[1].layer_counts == {"guard": 14, "skill": 18}


def test_external_adapter_manifest_maps_renamed_yaml_directory_and_audits_run(
    tmp_path,
):
    root = tmp_path / "AI经营判断核心V2"
    routes_dir = root / "routes_v2"
    routes_dir.mkdir(parents=True)
    (routes_dir / "router.yaml").write_text(
        """---
routers:
- id: traffic_drop_v2
  query_triggers:
  - 曝光下降
  - 花费变慢
""",
        encoding="utf-8",
    )
    (root / "commerce-one-adapter.yaml").write_text(
        """---
schema_version: 1
adapter:
  id: pdd-ai-judgment-yaml-v2
  source_format: ai_judgment_yaml_v2
detection:
  required_files:
  - routes_v2/router.yaml
files:
  include_extensions:
  - .yaml
layers:
  directories:
    routes_v2: router
acceptance:
  suite_id: ""
""",
        encoding="utf-8",
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        result = sync_local_knowledge(conn, root)
        row = conn.execute(
            """
            select layer, title, source_fragment
            from knowledge_documents
            where index_slot = 'active'
            """
        ).fetchone()
        run = conn.execute(
            """
            select source_format, adapter_id, manifest_origin, status
            from knowledge_index_runs
            """
        ).fetchone()

    assert result.adapter_id == "pdd-ai-judgment-yaml-v2"
    assert result.manifest_origin == "external"
    assert (row["layer"], row["title"], row["source_fragment"]) == (
        "router",
        "traffic_drop_v2",
        "traffic_drop_v2",
    )
    assert (
        run["source_format"],
        run["adapter_id"],
        run["manifest_origin"],
        run["status"],
    ) == (
        "ai_judgment_yaml_v2",
        "pdd-ai-judgment-yaml-v2",
        "external",
        "active",
    )


def test_invalid_external_manifest_leaves_active_index_untouched(tmp_path):
    root = tmp_path / "AI经营判断核心V2"
    root.mkdir()
    (root / "commerce-one-adapter.yaml").write_text(
        """---
schema_version: 1
adapter:
  id: invalid
  source_format: invalid_yaml
files:
  include_extensions: [.yaml]
layers:
  directories:
    routes_v2: router
acceptance:
  suite_id: unknown_suite
""",
        encoding="utf-8",
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at, index_slot, index_run_id
            ) values (
              'active', 'skill', '当前有效知识', '有效内容',
              '/knowledge/active.md', 'active', 0, 'active', 'manual'
            )
            """
        )
        conn.commit()

        with pytest.raises(ValueError, match="unsupported acceptance suite"):
            sync_local_knowledge(conn, root)
        rows = conn.execute(
            """
            select id, title, index_slot
            from knowledge_documents
            order by id
            """
        ).fetchall()
        run_count = conn.execute(
            "select count(*) from knowledge_index_runs"
        ).fetchone()[0]

    assert [(row["id"], row["title"], row["index_slot"]) for row in rows] == [
        ("active", "当前有效知识", "active")
    ]
    assert run_count == 0


def test_sync_local_knowledge_indexes_ai_judgment_yaml_and_removes_stale_rows(
    tmp_path,
):
    root = tmp_path / "AI经营判断核心"
    router_dir = root / "01_router"
    guard_dir = root / "03_rules"
    skill_dir = root / "04_skills"
    pack_dir = root / "06_packs"
    for directory in (router_dir, guard_dir, skill_dir, pack_dir):
        directory.mkdir(parents=True)

    (router_dir / "router-index.yaml").write_text(
        """---
routers:
- id: change_sku_or_not
  query_triggers:
  - 链接不动
  - 改SKU
  concepts:
  - SKU承接
""",
        encoding="utf-8",
    )
    (guard_dir / "action-guards.yaml").write_text(
        """---
guards:
- id: no_sku_unverified_price_pressure_high
  rule: SKU 未核验时，不把价格压力直接判为高。
""",
        encoding="utf-8",
    )
    (skill_dir / "pdd-link-diagnosis.skill.yaml").write_text(
        """---
skill:
  id: pdd-link-diagnosis
  name: 拼多多链接诊断
  scenario: link_diagnosis
query_terms:
- SKU
input_required:
  minimum:
  - orders
""",
        encoding="utf-8",
    )
    (pack_dir / "link-diagnosis.pack.yaml").write_text(
        """---
pack:
  id: link-diagnosis
  scenario: 拼多多链接诊断
query_terms:
- SKU
must_apply_guards:
- no_sku_unverified_price_pressure_high
""",
        encoding="utf-8",
    )

    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at
            ) values (
              'stale', 'skill', '旧知识', '旧内容',
              '/missing/旧知识.md', 'old', 0
            )
            """
        )
        conn.commit()

        result = sync_local_knowledge(conn, root)
        rows = conn.execute(
            """
            select
              id, layer, title, topic, status, source_path, source_fragment,
              index_slot, index_run_id
            from knowledge_documents
            order by layer, title
            """
        ).fetchall()
        runs = conn.execute(
            """
            select source_format, status, document_count
            from knowledge_index_runs
            """
        ).fetchall()
        retrieved = retrieve_knowledge(
            conn, query="这个链接不动，要不要改SKU？", limit=8
        )

    assert result.indexed_count == 4
    assert result.layer_counts == {
        "guard": 1,
        "pack": 1,
        "router": 1,
        "skill": 1,
    }
    assert "stale" not in {row["id"] for row in rows}
    assert {row["index_slot"] for row in rows} == {"active"}
    assert all(row["index_run_id"].startswith("kir_") for row in rows)
    assert [
        (row["source_format"], row["status"], row["document_count"]) for row in runs
    ] == [("ai_judgment_yaml_v1", "active", 4)]
    assert {row["source_fragment"] for row in rows} == {
        "change_sku_or_not",
        "link-diagnosis",
        "no_sku_unverified_price_pressure_high",
        "pdd-link-diagnosis",
    }
    assert {row["title"] for row in rows} == {
        "change_sku_or_not",
        "link-diagnosis",
        "no_sku_unverified_price_pressure_high",
        "拼多多链接诊断",
    }
    assert {item.layer for item in retrieved} >= {
        "guard",
        "pack",
        "router",
        "skill",
    }


def test_invalid_yaml_candidate_is_rejected_without_replacing_active_index(
    tmp_path,
):
    root = tmp_path / "AI经营判断核心"
    core_dir = root / "00_core"
    core_dir.mkdir(parents=True)
    (core_dir / "database-core.yaml").write_text(
        "database_core: [broken",
        encoding="utf-8",
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at
            ) values (
              'active', 'skill', '当前有效知识', '有效内容',
              '/knowledge/active.md', 'active', 0
            )
            """
        )
        conn.commit()

        with pytest.raises(ValueError, match="invalid YAML knowledge source"):
            sync_local_knowledge(conn, root)
        rows = conn.execute("select id, title from knowledge_documents").fetchall()

    assert [(row["id"], row["title"]) for row in rows] == [("active", "当前有效知识")]


def test_strict_acceptance_rejects_candidate_without_replacing_active_index(
    tmp_path,
):
    root = tmp_path / "AI经营判断核心"
    router_dir = root / "01_router"
    router_dir.mkdir(parents=True)
    (router_dir / "router-index.yaml").write_text(
        """---
routers:
- id: traffic_drop
  query_triggers:
  - 掉量
""",
        encoding="utf-8",
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at, index_slot, index_run_id
            ) values (
              'active', 'skill', '当前有效知识', '有效内容',
              '/knowledge/active.md', 'active', 0, 'active', 'manual'
            )
            """
        )
        conn.commit()

        with pytest.raises(ValueError, match="candidate knowledge index rejected"):
            sync_local_knowledge(conn, root, require_acceptance=True)
        active_rows = conn.execute(
            """
            select id, title
            from knowledge_documents
            where index_slot = 'active'
            """
        ).fetchall()
        candidate_rows = conn.execute(
            """
            select id, title
            from knowledge_documents
            where index_slot = 'candidate'
            """
        ).fetchall()
        rejected_runs = conn.execute(
            """
            select status, document_count, error_message, acceptance_json
            from knowledge_index_runs
            where status = 'rejected'
            """
        ).fetchall()

    assert [(row["id"], row["title"]) for row in active_rows] == [
        ("active", "当前有效知识")
    ]
    assert [row["title"] for row in candidate_rows] == ["traffic_drop"]
    assert len(rejected_runs) == 1
    assert rejected_runs[0]["document_count"] == 1
    assert "missing required layers" in rejected_runs[0]["error_message"]
    rejected_payload = json.loads(rejected_runs[0]["acceptance_json"])
    assert len(rejected_payload["cases"]) == 5
    assert {case["status"] for case in rejected_payload["cases"]} == {"not_run"}


def test_strict_acceptance_rejects_candidate_when_answer_quality_case_fails(
    tmp_path,
):
    root = tmp_path / "AI经营判断核心"
    for dirname in ("01_router", "03_rules", "04_skills", "06_packs"):
        (root / dirname).mkdir(parents=True)
    (root / "01_router" / "router-index.yaml").write_text(
        """---
routers:
- id: change_sku_or_not
  query_triggers:
  - 链接不动
  - 改SKU
- id: traffic_drop
  query_triggers:
  - 曝光
  - 花费
  - 衰败
""",
        encoding="utf-8",
    )
    (root / "03_rules" / "action-guards.yaml").write_text(
        """---
guards:
- id: no_profit_no_scale
  rule: 链接不动、改SKU、曝光、花费和衰败诊断中，利润未知时不要继续烧、放量或提投产。
""",
        encoding="utf-8",
    )
    (root / "03_rules" / "rule-index.yaml").write_text(
        """---
rules:
- id: traffic_drop_not_decay
  rule: 曝光和花费同步下降时，不直接判衰败。
""",
        encoding="utf-8",
    )
    (root / "04_skills" / "pdd-link-diagnosis.skill.yaml").write_text(
        """---
skill:
  id: pdd-link-diagnosis
  name: 拼多多链接诊断
  scenario: link_diagnosis
query_terms:
- SKU
- 投产
- 转化率
""",
        encoding="utf-8",
    )
    (root / "06_packs" / "link-diagnosis.pack.yaml").write_text(
        """---
pack:
  id: link-diagnosis
  scenario: 拼多多链接诊断
query_terms:
- SKU
- 竞品
- 投产
""",
        encoding="utf-8",
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at, index_slot, index_run_id
            ) values (
              'active', 'skill', '当前有效知识', '有效内容',
              '/knowledge/active.md', 'active', 0, 'active', 'manual'
            )
            """
        )
        conn.commit()

        with pytest.raises(ValueError, match="answer acceptance failed"):
            sync_local_knowledge(conn, root, require_acceptance=True)
        active_rows = conn.execute(
            """
            select id, title
            from knowledge_documents
            where index_slot = 'active'
            """
        ).fetchall()
        rejected_run = conn.execute(
            """
            select status, error_message, acceptance_json
            from knowledge_index_runs
            where status = 'rejected'
            """
        ).fetchone()

    assert [(row["id"], row["title"]) for row in active_rows] == [
        ("active", "当前有效知识")
    ]
    assert rejected_run["status"] == "rejected"
    assert "missing basis layers: metric" in rejected_run["error_message"]
    rejected_payload = json.loads(rejected_run["acceptance_json"])
    assert len(rejected_payload["cases"]) == 5
    assert "failed" in {case["status"] for case in rejected_payload["cases"]}
    assert any(case["errors"] for case in rejected_payload["cases"])
