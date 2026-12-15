"""Where the queries run. The SQL files are BigQuery Standard SQL and are the same for every engine.

- duckdb    Local, free. Loads GH Archive hourly files (real or sample) into a table with the BigQuery table's
            name and columns, then runs each query after sqlglot translates it from BigQuery SQL to DuckDB SQL.
- emulator  The BigQuery emulator (ghcr.io/goccy/bigquery-emulator) at an endpoint such as http://localhost:9050.
            Loads the same hourly files, then runs the SQL exactly as written. Only the endpoint differs from real
            BigQuery.
- bigquery  Real BigQuery and the public githubarchive dataset. It costs money past the free monthly quota, so it
            first does a dry run, prints how much data the query would read, and refuses to go over --max-gb.
"""
from __future__ import annotations

import glob
import json
import os
from pathlib import Path

COLUMNS = {
    "id": "VARCHAR", "type": "VARCHAR", "public": "BOOLEAN", "created_at": "TIMESTAMP", "payload": "JSON",
    "actor": "STRUCT(id BIGINT, login VARCHAR, gravatar_id VARCHAR, url VARCHAR, avatar_url VARCHAR)",
    "repo": "STRUCT(id BIGINT, name VARCHAR, url VARCHAR)",
    "org": "STRUCT(id BIGINT, login VARCHAR, gravatar_id VARCHAR, url VARCHAR, avatar_url VARCHAR)",
}


def render(sql: str, month: str) -> str:
    return sql.replace("{month}", month)


class DuckDBEngine:
    name = "duckdb"

    def __init__(self, hours: str, month: str, db: str | None = None, memory_limit: str | None = None):
        import duckdb
        self.duckdb = duckdb
        self.con = duckdb.connect()
        if memory_limit:
            self.con.execute(f"SET memory_limit = '{memory_limit}'")
        files = sorted(glob.glob(os.path.join(hours, "*.json.gz")))
        if not files:
            raise SystemExit(f"no hourly files (*.json.gz) in {hours}")
        self.files = len(files)
        # Real hours hold about 200,000 events each and take about 0.7 GB of memory per hour in an in-memory table,
        # so a few days of real files go into a compressed database file instead (--db).
        if db:
            for p in (db, db + ".wal"):
                if os.path.exists(p):
                    os.remove(p)
            self.con.execute("ATTACH ? AS githubarchive", [db])
        else:
            self.con.execute("ATTACH ':memory:' AS githubarchive")
        self.con.execute("CREATE SCHEMA githubarchive.month")
        cols = "{" + ", ".join(f"'{k}': '{v}'" for k, v in COLUMNS.items()) + "}"
        # Same columns as the githubarchive BigQuery tables; payload stays a JSON string there too.
        self.con.execute(
            f'CREATE TABLE githubarchive.month."{month}" AS '
            f"SELECT id, type, public, payload::VARCHAR AS payload, repo, actor, org, created_at "
            f"FROM read_json(?, format='newline_delimited', columns={cols}, timestampformat='%Y-%m-%dT%H:%M:%SZ')",
            [files])
        self.rows = self.con.execute(f'SELECT COUNT(*) FROM githubarchive.month."{month}"').fetchone()[0]

    def translate(self, sql: str) -> str:
        import sqlglot
        return sqlglot.transpile(sql, read="bigquery", write="duckdb")[0]

    def query(self, sql: str) -> list[dict]:
        cur = self.con.execute(self.translate(sql))
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur.fetchall()]


class BigQueryEngine:
    """Real BigQuery, or the emulator when endpoint is given. Needs: pip install -r requirements-bigquery.txt"""

    def __init__(self, project: str, endpoint: str | None = None, max_gb: float = 0.0, hours: str | None = None, month: str = ""):
        from google.api_core.client_options import ClientOptions
        from google.auth.credentials import AnonymousCredentials
        from google.cloud import bigquery
        self.bq = bigquery
        self.name = "emulator" if endpoint else "bigquery"
        self.max_bytes = int(max_gb * 1e9)
        if endpoint:
            self.client = bigquery.Client(project=project, client_options=ClientOptions(api_endpoint=endpoint),
                                          credentials=AnonymousCredentials())
            if hours:
                self._load_into_emulator(hours, month)
        else:
            self.client = bigquery.Client(project=project)

    def _load_into_emulator(self, hours: str, month: str) -> None:
        """Create githubarchive.month.MONTH in the emulator and insert the hourly files' events."""
        import gzip
        b = self.bq
        ds = b.Dataset(f"{self.client.project}.month")
        self.client.create_dataset(ds, exists_ok=True)
        user = [b.SchemaField(n, t) for n, t in (("id", "INT64"), ("login", "STRING"), ("gravatar_id", "STRING"),
                                                   ("url", "STRING"), ("avatar_url", "STRING"))]
        schema = [b.SchemaField("type", "STRING"), b.SchemaField("public", "BOOL"), b.SchemaField("payload", "STRING"),
                  b.SchemaField("repo", "RECORD", fields=[b.SchemaField("id", "INT64"), b.SchemaField("name", "STRING"),
                                                         b.SchemaField("url", "STRING")]),
                  b.SchemaField("actor", "RECORD", fields=user), b.SchemaField("org", "RECORD", fields=user),
                  b.SchemaField("created_at", "TIMESTAMP"), b.SchemaField("id", "STRING")]
        table = self.client.create_table(b.Table(f"{self.client.project}.month.{month}", schema=schema), exists_ok=True)
        for f in sorted(glob.glob(os.path.join(hours, "*.json.gz"))):
            with gzip.open(f, "rt") as fh:
                rows = [json.loads(line) for line in fh if line.strip()]
            for r in rows:
                r["payload"] = json.dumps(r["payload"])
                r["created_at"] = r["created_at"].replace("T", " ").replace("Z", "")
            errors = self.client.insert_rows_json(table, rows)
            if errors:
                raise RuntimeError(errors[:3])

    def translate(self, sql: str) -> str:
        if self.name == "emulator":  # the emulator's project stands in for the public githubarchive project
            return sql.replace("`githubarchive.", f"`{self.client.project}.")
        return sql

    def query(self, sql: str) -> list[dict]:
        sql = self.translate(sql)
        if self.name == "bigquery":
            dry = self.client.query(sql, job_config=self.bq.QueryJobConfig(dry_run=True, use_query_cache=False))
            need = dry.total_bytes_processed
            print(f"dry run: this query reads {need / 1e9:.2f} GB")
            if need > self.max_bytes:
                raise SystemExit(f"stopped: {need / 1e9:.2f} GB is over --max-gb {self.max_bytes / 1e9:.2f}")
            job = self.client.query(sql, job_config=self.bq.QueryJobConfig(maximum_bytes_billed=self.max_bytes))
        else:
            job = self.client.query(sql)
        return [dict(r.items()) for r in job.result()]


def sql_files(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.sql"))
