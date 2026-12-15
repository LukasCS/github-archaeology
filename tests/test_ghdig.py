import json
import types

import pytest

from conftest import ROOT
from ghdig.check import compare
from ghdig.dig import dig
from ghdig.engines import COLUMNS, BigQueryEngine, DuckDBEngine, render, sql_files
from ghdig.sample import make_sample


def test_sample_is_repeatable(tmp_path):
    a = make_sample(tmp_path / "a", users=100, repos=30, days=30, seed=3)
    b = make_sample(tmp_path / "b", users=100, repos=30, days=30, seed=3)
    assert a == b
    assert sorted(p.name for p in (tmp_path / "a").glob("*.json.gz"))[0] == "2026-11-01-0.json.gz"


def test_every_query_is_bigquery_sql_on_the_archive_table():
    files = sql_files(ROOT / "sql")
    assert len(files) == 7
    for f in files:
        text = f.read_text()
        assert "`githubarchive.month.{month}`" in text
        assert "`githubarchive.month.202611`" in render(text, "202611")


def test_loader_keeps_the_bigquery_columns(small):
    hours, truth = small
    eng = DuckDBEngine(str(hours), "202611")
    cols = dict((r[0], r[1]) for r in eng.con.execute('DESCRIBE githubarchive.month."202611"').fetchall())
    assert set(cols) == set(COLUMNS)
    assert cols["payload"] == "VARCHAR"  # a JSON string, as in the BigQuery table
    assert eng.rows == truth["events"]


def test_queries_find_what_was_planted(small):
    hours, truth = small
    rep = dig(DuckDBEngine(str(hours), "202611"), "202611")
    failed = [text for ok, text in compare(rep, truth) if not ok]
    assert not failed
    json.dumps(rep)  # the report must be plain JSON for the page


def test_real_bigquery_stops_before_reading_too_much(capsys):
    class Job:
        total_bytes_processed = 120 * 10**9

    class Client:
        def query(self, sql, job_config=None):
            assert job_config.dry_run, "a real query ran before the dry run"
            return Job()

    eng = object.__new__(BigQueryEngine)
    eng.name, eng.client, eng.max_bytes = "bigquery", Client(), 50 * 10**9
    eng.bq = types.SimpleNamespace(QueryJobConfig=lambda **kw: types.SimpleNamespace(**{"dry_run": False, **kw}))
    with pytest.raises(SystemExit, match="over --max-gb"):
        eng.query("SELECT 1 FROM `githubarchive.month.202410`")
    assert "120.00 GB" in capsys.readouterr().out


def test_emulator_points_the_dataset_at_its_own_project():
    eng = object.__new__(BigQueryEngine)
    eng.name, eng.client = "emulator", types.SimpleNamespace(project="test")
    assert eng.translate("FROM `githubarchive.month.202611`") == "FROM `test.month.202611`"
