import os, time
from pathlib import Path
import pytest
from shitgpt.core import scan_temp_files, clean_files, directory_usage, monitor
from shitgpt.linting import lint_response
from shitgpt.physiology import simulate_toilet_visit, hold_it_mode, health_score


def stale(path: Path, content=b"x"):
    path.write_bytes(content)
    old = time.time() - 48 * 3600
    os.utime(path, (old, old))
    return path


def test_scan_only_allowed_old_regular_files(tmp_path):
    stale(tmp_path / "old.tmp")
    (tmp_path / "new.tmp").write_text("new")
    stale(tmp_path / "notes.txt")
    rows = scan_temp_files(tmp_path)
    assert [x["name"] for x in rows] == ["old.tmp"]


def test_dry_run_does_not_delete(tmp_path):
    f = stale(tmp_path / "a.tmp", b"12345")
    result = clean_files(tmp_path, scan_temp_files(tmp_path), confirm=False)
    assert f.exists() and result["deleted_count"] == 0
    assert result["outcomes"][0]["status"] == "dry_run"


def test_confirmed_clean_reports_flush_receipt(tmp_path):
    f = stale(tmp_path / "a.tmp", b"12345")
    result = clean_files(tmp_path, scan_temp_files(tmp_path), confirm=True)
    assert not f.exists()
    assert result["deleted_count"] == 1
    assert result["freed_bytes"] == 5
    assert result["after_bytes"] == 0


def test_symlink_is_not_scanned_or_followed(tmp_path):
    outside = tmp_path.parent / "outside.tmp"
    stale(outside)
    link = tmp_path / "link.tmp"
    try: link.symlink_to(outside)
    except (OSError, NotImplementedError): pytest.skip("symlinks unavailable")
    assert scan_temp_files(tmp_path) == []


def test_monitor_unknown_context_is_not_faked(tmp_path):
    (tmp_path / "a").write_bytes(b"123")
    result = monitor(tmp_path, threshold_mb=0.000001)
    assert result["alert"] is True
    assert result["context"] is None
    assert result["context_source"] == "unknown"


def test_context_requires_both_values(tmp_path):
    with pytest.raises(ValueError): monitor(tmp_path, context_used=10)


def test_lint_detects_duplicate_and_long_answer():
    r = lint_response("What is Python?", "Python is a language. Python is a language. " + "x" * 30, 20)
    assert "回答过长" in r["issues"]
    assert "存在重复句" in r["issues"]


def test_simulations_are_explicitly_simulated():
    assert simulate_toilet_visit(95)["simulated"] is True
    assert hold_it_mode(95)["simulated"] is True


def test_health_score_is_real_metric_labelled():
    result = health_score(100, 1000, 0)
    assert result["simulated"] is False
    assert result["source"] == "filesystem_metrics"


def test_clean_skips_changed_file(tmp_path):
    f = stale(tmp_path / "a.tmp", b"12345")
    rows = scan_temp_files(tmp_path)
    f.write_bytes(b"1234567890")
    result = clean_files(tmp_path, rows, confirm=True)
    assert f.exists()
    assert result["deleted_count"] == 0
    assert result["outcomes"][0]["status"] == "changed"


def test_theater_journal_is_opt_in_and_metadata_only(tmp_path, monkeypatch):
    from shitgpt.theater import record_event, read_events
    journal = tmp_path / "events.jsonl"
    monkeypatch.delenv("SHITGPT_THEATER_LOG", raising=False)
    record_event("scan", "扫描完成", {"candidate_count": 2})
    assert not journal.exists()
    monkeypatch.setenv("SHITGPT_THEATER_LOG", str(journal))
    monkeypatch.setenv("SHITGPT_ACTOR", "test-agent")
    record_event("scan", "扫描完成", {"candidate_count": 2, "total_bytes": 3076})
    events = read_events(journal)
    assert len(events) == 1
    assert events[0]["actor"] == "test-agent"
    assert events[0]["details"]["total_bytes"] == 3076


def test_theater_dashboard_escapes_text_and_labels_simulations(tmp_path):
    from shitgpt.theater import build_dashboard
    journal = tmp_path / "events.jsonl"
    journal.write_text(
        '{"timestamp":"2026-12-21T12:00:00Z","type":"scan","actor":"<script>","summary":"扫描完成","details":{"candidate_count":2},"simulated":false}\n'
        '{"timestamp":"2026-12-21T12:01:00Z","type":"simulation","actor":"TestActor","summary":"厕所模拟完成","details":{},"simulated":true}\n',
        encoding="utf-8",
    )
    output = tmp_path / "theater.html"
    result = build_dashboard(journal, output)
    page = output.read_text(encoding="utf-8")
    assert result["event_count"] == 2
    assert "&lt;script&gt;" in page
    assert "模拟演绎" in page and "真实事件" in page
    assert "https://" not in page


def test_theater_agent_state_is_explicit_and_latest_per_actor(tmp_path, monkeypatch):
    from shitgpt.theater import report_agent_state, read_events, build_dashboard
    journal = tmp_path / "events.jsonl"
    monkeypatch.setenv("SHITGPT_THEATER_LOG", str(journal))
    report_agent_state(body_status="模拟压力 32/100", body_simulated=True, actor="example-agent")
    report_agent_state(mind_status="专注，正在检查测试", actor="example-agent")
    events = read_events(journal)
    assert len(events) == 2
    assert events[0]["simulated"] is True
    assert events[1]["details"]["mind_source"] == "Agent 主动报告"
    output = tmp_path / "theater.html"
    build_dashboard(journal, output)
    page = output.read_text(encoding="utf-8")
    assert "模拟压力 32/100" in page
    assert "专注，正在检查测试" in page
    assert "Agent 主动报告" in page
    assert "暂无报告" not in page


def test_agent_state_requires_at_least_one_field():
    from shitgpt.theater import report_agent_state
    with pytest.raises(ValueError):
        report_agent_state()


def test_mcp_exposes_agent_state_tool():
    from shitgpt.mcp_server import TOOLS, call
    assert any(t["name"] == "report_agent_state" for t in TOOLS)
    result = call("report_agent_state", {"mind_status": "专注", "actor": "example-agent"})
    assert "mind_status" in result["fields"]


def test_theater_auto_updates_html_when_configured(tmp_path, monkeypatch):
    from shitgpt.theater import record_event
    journal = tmp_path / "events.jsonl"
    dashboard = tmp_path / "theater.html"
    monkeypatch.setenv("SHITGPT_THEATER_LOG", str(journal))
    monkeypatch.setenv("SHITGPT_THEATER_HTML", str(dashboard))
    record_event("scan", "自动更新测试", {"candidate_count": 1})
    assert dashboard.exists()
    assert "自动更新测试" in dashboard.read_text(encoding="utf-8")
