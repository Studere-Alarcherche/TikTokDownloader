from pathlib import Path
import sqlite3
from typing import Union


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
          id text primary key,
          layer text not null,
          title text not null,
          topic text not null default '',
          status text not null default '',
          body text not null,
          source_path text not null unique,
          content_sha256 text not null,
          source_modified_at real not null,
          indexed_at text not null default current_timestamp
        );
        """
    )
    conn.commit()
