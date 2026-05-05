import time
from pathlib import Path
import pytest
from agent_manager.context_scanner import ContextScanner


def test_returns_empty_for_project_with_no_claude_dir(tmp_path):
    scanner = ContextScanner(tmp_path)
    assert scanner.get_context_files() == []


def test_finds_markdown_in_claude_plans(tmp_path):
    plans_dir = tmp_path / ".claude" / "plans"
    plans_dir.mkdir(parents=True)
    plan = plans_dir / "2026-05-05-my-plan.md"
    plan.write_text("# Plan")
    scanner = ContextScanner(tmp_path)
    files = scanner.get_context_files()
    assert plan in files


def test_finds_markdown_in_claude_root(tmp_path):
    claude_dir = tmp_path / ".claude"
    claude_dir.mkdir()
    spec = claude_dir / "CLAUDE.md"
    spec.write_text("# Notes")
    scanner = ContextScanner(tmp_path)
    files = scanner.get_context_files()
    assert spec in files


def test_sorted_by_modification_time_newest_first(tmp_path):
    plans_dir = tmp_path / ".claude" / "plans"
    plans_dir.mkdir(parents=True)
    old = plans_dir / "old.md"
    old.write_text("old")
    time.sleep(0.05)
    new = plans_dir / "new.md"
    new.write_text("new")
    scanner = ContextScanner(tmp_path)
    files = scanner.get_context_files()
    assert files[0] == new
    assert files[1] == old


def test_has_context_returns_false_when_empty(tmp_path):
    scanner = ContextScanner(tmp_path)
    assert scanner.has_context() is False


def test_has_context_returns_true_when_files_exist(tmp_path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "notes.md").write_text("hi")
    scanner = ContextScanner(tmp_path)
    assert scanner.has_context() is True
