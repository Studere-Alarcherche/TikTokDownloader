from pathlib import Path
import sqlite3
from typing import Union

from commerce_one.commerce_os.schema import initialize_commerce_os_schema


PathLike = Union[str, Path]


def connect(path: PathLike) -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("pragma foreign_keys = on")
    conn.execute("pragma journal_mode = wal")
    return conn


def initialize_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        create table if not exists tasks (
          id integer primary key autoincrement,
          task_type text not null,
          params_json text not null default '{}',
          status text not null default 'queued',
          created_at text not null default current_timestamp,
          latest_run_id integer
        );

        create table if not exists runs (
          id integer primary key autoincrement,
          task_id integer not null references tasks(id),
          attempt_no integer not null,
          status text not null,
          started_at text,
          finished_at text,
          result_summary_json text,
          error_message text
        );

        create table if not exists events (
          id integer primary key autoincrement,
          type text not null,
          ref_kind text not null,
          ref_id integer not null,
          payload_json text not null default '{}',
          created_at text not null default current_timestamp
        );

        create table if not exists raw_assets (
          id integer primary key autoincrement,
          run_id integer references runs(id),
          asset_kind text not null,
          path text not null,
          sha256 text,
          mime text,
          source_url text,
          created_at text not null default current_timestamp
        );

        create table if not exists staging_rows (
          id integer primary key autoincrement,
          source_name text not null,
          data_kind text not null,
          row_index integer not null,
          row_json text not null,
          created_at text not null default current_timestamp
        );

        create table if not exists product_snapshots (
          id integer primary key autoincrement,
          source_staging_row_id integer not null references staging_rows(id),
          title text not null,
          shop_name text,
          display_price text not null,
          sales_text text,
          product_url text,
          created_at text not null default current_timestamp
        );

        create table if not exists backend_metrics (
          id integer primary key autoincrement,
          source_staging_row_id integer not null references staging_rows(id),
          metric_date text not null,
          impressions text,
          clicks text,
          visitors text,
          orders text,
          gmv text,
          roi text,
          created_at text not null default current_timestamp
        );

        create table if not exists sku_snapshots (
          id integer primary key autoincrement,
          source_staging_row_id integer not null references staging_rows(id),
          sku_label text not null,
          size text,
          sheets_count text,
          gsm text,
          sku_price text not null,
          stock_text text,
          created_at text not null default current_timestamp
        );

        create table if not exists knowledge_cards (
          id text primary key,
          source_report text not null,
          title text not null,
          problem_type text not null,
          principle text not null,
          forbidden_outputs_json text not null default '[]',
          required_evidence_json text not null default '[]',
          suggested_output_slot_json text not null default '[]',
          citation_text text not null default '',
          source_path text not null default '',
          updated_at text not null default current_timestamp
        );

        create table if not exists decision_cards (
          id text primary key,
          target_id text not null,
          own_link_id text not null,
          problem_type text not null,
          payload_json text not null,
          created_at text not null default current_timestamp
        );

        create table if not exists decision_reviews (
          id text primary key,
          decision_card_id text not null references decision_cards(id),
          outcome text not null check (
            outcome in ('improved', 'unchanged', 'worse', 'inconclusive')
          ),
          action_executed integer not null check (action_executed in (0, 1)),
          observed_metrics text not null default '',
          notes text not null default '',
          reviewed_at text not null default current_timestamp
        );

        create table if not exists rule_review_notes (
          id text primary key,
          rule_id text not null,
          review_status text not null check (
            review_status in (
              'continue_observing',
              'needs_more_samples',
              'possibly_too_broad',
              'revision_candidate'
            )
          ),
          note text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists knowledge_source_review_notes (
          id text primary key,
          document_id text not null,
          review_status text not null check (
            review_status in (
              'continue_using',
              'needs_more_samples',
              'possibly_outdated',
              'revision_candidate'
            )
          ),
          note text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists rule_candidate_processing (
          id text primary key,
          rule_id text not null,
          processing_status text not null check (
            processing_status in ('deferred', 'reviewed', 'draft_created')
          ),
          note text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists knowledge_documents (
          id text not null,
          layer text not null,
          title text not null,
          topic text not null default '',
          status text not null default '',
          body text not null,
          source_path text not null,
          source_fragment text not null default '',
          content_sha256 text not null,
          source_modified_at real not null,
          index_run_id text not null default 'legacy-active',
          index_slot text not null default 'active' check (
            index_slot in ('active', 'candidate')
          ),
          indexed_at text not null default current_timestamp,
          primary key (id, index_slot)
        );

        create table if not exists knowledge_index_runs (
          id text primary key,
          source_root text not null,
          source_format text not null,
          adapter_id text not null default 'legacy',
          manifest_origin text not null default 'built_in',
          status text not null check (
            status in ('candidate', 'active', 'rejected')
          ),
          document_count integer not null default 0,
          layer_counts_json text not null default '{}',
          acceptance_json text not null default '{}',
          error_message text not null default '',
          created_at text not null default current_timestamp,
          activated_at text
        );

        create table if not exists case_units (
          case_id text primary key,
          artifact_id text not null,
          packet_id text not null,
          problem text not null,
          facts_json text not null default '[]',
          decision text not null,
          action_taken text not null default '',
          outcome_label text not null,
          lesson text not null default '',
          source_refs_json text not null default '[]',
          confirmation_json text not null default '{}',
          artifact_payload_json text not null default '{}',
          created_at text not null default current_timestamp
        );

        create table if not exists case_unit_review_notes (
          id text primary key,
          case_id text not null,
          review_status text not null check (
            review_status in ('deferred', 'reviewed', 'knowledge_candidate')
          ),
          note text not null default '',
          created_at text not null default current_timestamp
        );
        """
    )
    initialize_commerce_os_schema(conn)
    _migrate_knowledge_documents(conn)
    _migrate_knowledge_index_runs(conn)
    conn.commit()


def _migrate_knowledge_documents(conn: sqlite3.Connection) -> None:
    columns = {
        row["name"] for row in conn.execute("pragma table_info(knowledge_documents)")
    }
    unique_source_path = False
    for row in conn.execute("pragma index_list(knowledge_documents)"):
        if not row["unique"] or row["origin"] == "pk":
            continue
        indexed_columns = [
            info["name"] for info in conn.execute(f"pragma index_info('{row['name']}')")
        ]
        if indexed_columns == ["source_path"]:
            unique_source_path = True
            break
    if (
        "source_fragment" in columns
        and "index_run_id" in columns
        and "index_slot" in columns
        and _knowledge_documents_primary_key(conn) == ["id", "index_slot"]
        and not unique_source_path
    ):
        return

    conn.executescript(
        """
        alter table knowledge_documents rename to knowledge_documents_legacy;

        create table knowledge_documents (
          id text not null,
          layer text not null,
          title text not null,
          topic text not null default '',
          status text not null default '',
          body text not null,
          source_path text not null,
          source_fragment text not null default '',
          content_sha256 text not null,
          source_modified_at real not null,
          index_run_id text not null default 'legacy-active',
          index_slot text not null default 'active' check (
            index_slot in ('active', 'candidate')
          ),
          indexed_at text not null default current_timestamp,
          primary key (id, index_slot)
        );
        """
    )
    legacy_columns = {
        row["name"]
        for row in conn.execute("pragma table_info(knowledge_documents_legacy)")
    }
    fragment_expression = (
        "source_fragment" if "source_fragment" in legacy_columns else "''"
    )
    index_run_expression = (
        "index_run_id" if "index_run_id" in legacy_columns else "'legacy-active'"
    )
    index_slot_expression = (
        "index_slot" if "index_slot" in legacy_columns else "'active'"
    )
    conn.execute(
        f"""
        insert into knowledge_documents (
          id, layer, title, topic, status, body, source_path, source_fragment,
          content_sha256, source_modified_at, index_run_id, index_slot,
          indexed_at
        )
        select
          id, layer, title, topic, status, body, source_path,
          {fragment_expression}, content_sha256, source_modified_at,
          {index_run_expression}, {index_slot_expression}, indexed_at
        from knowledge_documents_legacy
        """
    )
    conn.execute("drop table knowledge_documents_legacy")


def _knowledge_documents_primary_key(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute("pragma table_info(knowledge_documents)").fetchall()
    return [
        row["name"]
        for row in sorted(
            (row for row in rows if row["pk"]),
            key=lambda item: item["pk"],
        )
    ]


def _migrate_knowledge_index_runs(conn: sqlite3.Connection) -> None:
    columns = {
        row["name"] for row in conn.execute("pragma table_info(knowledge_index_runs)")
    }
    if "adapter_id" not in columns:
        conn.execute(
            """
            alter table knowledge_index_runs
            add column adapter_id text not null default 'legacy'
            """
        )
    if "manifest_origin" not in columns:
        conn.execute(
            """
            alter table knowledge_index_runs
            add column manifest_origin text not null default 'built_in'
            """
        )
