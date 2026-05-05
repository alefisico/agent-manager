import os
import tempfile
from pathlib import Path
from datetime import date
import pytest
from agent_manager.registry import Registry, Project


def make_registry(tmp_path):
    config_file = tmp_path / "projects.yaml"
    return Registry(config_path=config_file)


def test_empty_registry_returns_no_projects(tmp_path):
    r = make_registry(tmp_path)
    assert r.projects == []


def test_add_project_persists(tmp_path):
    r = make_registry(tmp_path)
    r.add_project("/home/user/myproject")
    r2 = make_registry(tmp_path)
    assert len(r2.projects) == 1
    assert r2.projects[0].path == "/home/user/myproject"
    assert r2.projects[0].name == "myproject"


def test_add_project_uses_folder_name(tmp_path):
    r = make_registry(tmp_path)
    r.add_project("/home/user/bbWW")
    assert r.projects[0].name == "bbWW"


def test_remove_project(tmp_path):
    r = make_registry(tmp_path)
    r.add_project("/home/user/myproject")
    r.remove_project("/home/user/myproject")
    r2 = make_registry(tmp_path)
    assert r2.projects == []


def test_add_duplicate_is_idempotent(tmp_path):
    r = make_registry(tmp_path)
    r.add_project("/home/user/myproject")
    r.add_project("/home/user/myproject")
    assert len(r.projects) == 1


def test_project_added_date_is_today(tmp_path):
    r = make_registry(tmp_path)
    r.add_project("/home/user/myproject")
    assert r.projects[0].added == date.today().isoformat()
