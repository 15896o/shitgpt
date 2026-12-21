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
