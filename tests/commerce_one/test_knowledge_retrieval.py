from commerce_one.core.db import connect, initialize_schema
from commerce_one.knowledge.retrieval import (
    retrieve_knowledge,
    route_problem,
)


def _insert_document(
    conn,
    *,
    document_id,
    layer,
    title,
    topic,
    body,
    source_path,
    status="",
):
    conn.execute(
        """
        insert into knowledge_documents (
          id,
          layer,
          title,
          topic,
          status,
          body,
          source_path,
          content_sha256,
          source_modified_at
        ) values (?, ?, ?, ?, ?, ?, ?, '0', 0)
        """,
        (
            document_id,
            layer,
            title,
            topic,
            status,
            body,
            source_path,
        ),
    )


def test_route_problem_combines_data_profit_and_stage_topics():
    route = route_problem(
        "近3天曝光下降，点击率稳定，转化率下降，竞品降价，利润未知，前两天提过投产"
    )

    assert "数据诊断" in route.topics
    assert "定价利润" in route.topics
    assert "链接生命周期" in route.topics
    assert "竞品" in route.terms
    assert "投产" in route.terms


def test_retrieve_knowledge_prioritizes_sop_and_skill_over_temporal_rules(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        _insert_document(
            conn,
            document_id="sop-data",
            layer="sop",
            title="数据诊断｜可复用SOP",
            topic="数据诊断",
            body="曝光、点击率、转化率、花费、订单和利润要联动判断。",
            source_path="/knowledge/SOP-06.md",
            status="可复用SOP",
        )
        _insert_document(
            conn,
            document_id="skill-stage",
            layer="skill",
            title="链接日检与异常诊断",
            topic="链接生命周期",
            body="先定阶段，再判断异常来源和最近动作。",
            source_path="/knowledge/SK-14.md",
            status="规范化电商 Skill",
        )
        _insert_document(
            conn,
            document_id="stable-profit",
            layer="stable_logic",
            title="定价利润｜操作规则",
            topic="定价利润",
            body="利润未知时不能直接扩大投入。",
            source_path="/knowledge/F-020.md",
            status="聚合事实簇",
        )
        _insert_document(
            conn,
            document_id="temporal-price",
            layer="temporal_rule",
            title="竞品降价与平台比价规则",
            topic="定价利润",
            body="竞品降价可能影响平台比价。",
            source_path="/knowledge/T-020.md",
            status="时效材料",
        )
        conn.commit()

        results = retrieve_knowledge(
            conn,
            query="曝光下降，点击率稳定，转化下降，竞品降价，利润未知",
            limit=4,
        )

    assert results[0].layer in {"sop", "skill"}
    assert {result.layer for result in results[:3]} >= {
        "sop",
        "skill",
        "stable_logic",
    }
    assert results[-1].layer == "temporal_rule"
    assert results[-1].is_temporal is True
    assert results[0].source_path.startswith("/knowledge/")


def test_retrieve_knowledge_reads_active_index_by_default(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        _insert_document(
            conn,
            document_id="active-data",
            layer="sop",
            title="活动索引数据诊断",
            topic="数据诊断",
            body="曝光、点击率、转化率必须联动判断。",
            source_path="/knowledge/active.md",
        )
        _insert_document(
            conn,
            document_id="candidate-data",
            layer="sop",
            title="候选索引数据诊断",
            topic="数据诊断",
            body="候选曝光、点击率、转化率。",
            source_path="/knowledge/candidate.md",
        )
        conn.execute(
            """
            update knowledge_documents
            set index_slot = 'candidate'
            where id = 'candidate-data'
            """
        )
        conn.commit()

        results = retrieve_knowledge(
            conn,
            query="曝光下降，点击率稳定，转化率下降",
            limit=8,
        )

    assert [result.document_id for result in results] == ["active-data"]
