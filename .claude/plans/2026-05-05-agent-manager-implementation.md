# Agent Manager Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a tmux-based Textual TUI that manages multiple Claude Code sessions across projects, with a project sidebar, embedded Claude session pane, and optional context panel showing plans/subagent activity.

**Architecture:** A Python Textual app runs inside a dedicated `agent-manager` tmux session. Each registered project gets its own tmux window with Claude Code running in it. The TUI embeds the active project's tmux pane in the center, with a sidebar for project switching and an optional right panel reading `.claude/` context files.

**Tech Stack:** Python 3.12, Textual, libtmux, PyYAML, watchdog, tmux

---

## File Structure

```
agent-manager/
├── pyproject.toml                      # project metadata & deps
├── am                                  # shell script CLI entry point
├── src/
│   └── agent_manager/
│       ├── __init__.py
│       ├── registry.py                 # load/save/watch projects.yaml
│       ├── tmux_manager.py             # create/attach/query tmux sessions & windows
│       ├── context_scanner.py          # scan .claude/ for plans & tasks
│       ├── app.py                      # Textual App root, keybindings, layout
│       └── widgets/
│           ├── __init__.py
│           ├── project_list.py         # left sidebar
│           ├── session_pane.py         # center panel — tmux pane embed
│           └── context_panel.py        # right panel — plans/tasks viewer
└── tests/
    ├── test_registry.py
    ├── test_tmux_manager.py
    └── test_context_scanner.py
```

---

## Task 1: Project Setup & Dependencies

**Files:**
- Create: `pyproject.toml`
- Create: `src/agent_manager/__init__.py`
- Create: `src/agent_manager/widgets/__init__.py`

- [ ] **Step 1: Install tmux**

```bash
sudo apt-get install -y tmux
```
Expected: `tmux -V` prints `tmux 3.x`

- [ ] **Step 2: Create pyproject.toml**

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "agent-manager"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "textual>=0.80.0",
    "libtmux>=0.37.0",
    "pyyaml>=6.0",
    "watchdog>=4.0",
]

[project.scripts]
agent-manager = "agent_manager.app:main"

[tool.setuptools.packages.find]
where = ["src"]
```

- [ ] **Step 3: Install Python dependencies**

```bash
pip3 install -e ".[dev]" 2>/dev/null || pip3 install textual libtmux pyyaml watchdog
```
Expected: no errors, `python3 -c "import textual, libtmux, yaml, watchdog; print('ok')"` prints `ok`

- [ ] **Step 4: Create package init files**

`src/agent_manager/__init__.py` — empty file.

`src/agent_manager/widgets/__init__.py` — empty file.

- [ ] **Step 5: Create directory structure**

```bash
mkdir -p src/agent_manager/widgets tests
touch src/agent_manager/__init__.py src/agent_manager/widgets/__init__.py
touch tests/__init__.py
```

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/ tests/
git commit -m "chore: project setup and dependencies"
```

---

## Task 2: Project Registry

**Files:**
- Create: `src/agent_manager/registry.py`
- Create: `tests/test_registry.py`

The registry loads and saves `~/.config/agent-manager/projects.yaml`. Each project has a `name`, `path`, and `added` date.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_registry.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd /home/alejandro/work/agent-manager
python3 -m pytest tests/test_registry.py -v
```
Expected: `ImportError` or `ModuleNotFoundError` for `agent_manager.registry`

- [ ] **Step 3: Implement registry.py**

Create `src/agent_manager/registry.py`:

```python
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
import yaml


@dataclass
class Project:
    name: str
    path: str
    added: str


@dataclass
class Registry:
    config_path: Path
    projects: list[Project] = field(default_factory=list)

    def __post_init__(self):
        self.config_path = Path(self.config_path)
        self._load()

    def _load(self):
        if not self.config_path.exists():
            self.projects = []
            return
        data = yaml.safe_load(self.config_path.read_text()) or {}
        self.projects = [
            Project(**p) for p in data.get("projects", [])
        ]

    def _save(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"projects": [{"name": p.name, "path": p.path, "added": p.added} for p in self.projects]}
        self.config_path.write_text(yaml.dump(data, default_flow_style=False))

    def add_project(self, path: str) -> Project:
        path = str(Path(path).resolve())
        if any(p.path == path for p in self.projects):
            return next(p for p in self.projects if p.path == path)
        project = Project(
            name=Path(path).name,
            path=path,
            added=date.today().isoformat(),
        )
        self.projects.append(project)
        self._save()
        return project

    def remove_project(self, path: str):
        path = str(Path(path).resolve())
        self.projects = [p for p in self.projects if p.path != path]
        self._save()

    def reload(self):
        self._load()


def default_registry() -> Registry:
    config_path = Path.home() / ".config" / "agent-manager" / "projects.yaml"
    return Registry(config_path=config_path)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_registry.py -v
```
Expected: all 6 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/agent_manager/registry.py tests/test_registry.py
git commit -m "feat: project registry with YAML persistence"
```

---

## Task 3: Tmux Manager

**Files:**
- Create: `src/agent_manager/tmux_manager.py`
- Create: `tests/test_tmux_manager.py`

Manages the `agent-manager` tmux session and per-project windows. Uses `libtmux`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_tmux_manager.py`:

```python
import pytest
import libtmux
from unittest.mock import MagicMock, patch
from agent_manager.tmux_manager import TmuxManager


def test_ensure_session_creates_if_missing():
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_server.find_where.return_value = None
        mock_session = MagicMock()
        mock_server.new_session.return_value = mock_session

        mgr = TmuxManager()
        session = mgr.ensure_session()

        mock_server.new_session.assert_called_once_with(
            session_name="agent-manager",
            start_directory=pytest.approx(str(__import__("pathlib").Path.home())),
        )


def test_get_or_create_window_creates_new(tmp_path):
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_session.find_where.return_value = None
        mock_window = MagicMock()
        mock_session.new_window.return_value = mock_window

        mgr = TmuxManager()
        window = mgr.get_or_create_window("myproject", str(tmp_path))

        mock_session.new_window.assert_called_once()


def test_get_or_create_window_reuses_existing(tmp_path):
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_window = MagicMock()
        mock_session.find_where.return_value = mock_window

        mgr = TmuxManager()
        window = mgr.get_or_create_window("myproject", str(tmp_path))

        mock_session.new_window.assert_not_called()
        assert window == mock_window


def test_is_claude_running_checks_pane_content():
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_window = MagicMock()
        mock_session.find_where.return_value = mock_window
        mock_pane = MagicMock()
        mock_window.attached_pane = mock_pane
        mock_pane.cmd.return_value.stdout = ["claude"]

        mgr = TmuxManager()
        assert mgr.is_claude_running("myproject") is True
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_tmux_manager.py -v
```
Expected: `ImportError` for `agent_manager.tmux_manager`

- [ ] **Step 3: Implement tmux_manager.py**

Create `src/agent_manager/tmux_manager.py`:

```python
from __future__ import annotations
from pathlib import Path
import libtmux


SESSION_NAME = "agent-manager"


class TmuxManager:
    def __init__(self):
        self._server = libtmux.Server()

    def ensure_session(self) -> libtmux.Session:
        session = self._server.find_where({"session_name": SESSION_NAME})
        if session is None:
            session = self._server.new_session(
                session_name=SESSION_NAME,
                start_directory=str(Path.home()),
            )
        return session

    def get_or_create_window(self, project_name: str, project_path: str) -> libtmux.Window:
        session = self.ensure_session()
        window = session.find_where({"window_name": project_name})
        if window is None:
            window = session.new_window(
                window_name=project_name,
                start_directory=project_path,
                attach=False,
            )
            pane = window.attached_pane
            pane.send_keys("claude", enter=True)
        return window

    def switch_to_window(self, project_name: str):
        session = self.ensure_session()
        window = session.find_where({"window_name": project_name})
        if window:
            window.select_window()

    def get_window_pane_id(self, project_name: str) -> str | None:
        session = self.ensure_session()
        window = session.find_where({"window_name": project_name})
        if window is None:
            return None
        return window.attached_pane.get("pane_id")

    def is_claude_running(self, project_name: str) -> bool:
        session = self.ensure_session()
        window = session.find_where({"window_name": project_name})
        if window is None:
            return False
        result = window.attached_pane.cmd("display-message", "-p", "#{pane_current_command}")
        return "claude" in " ".join(result.stdout).lower()

    def remove_window(self, project_name: str):
        session = self.ensure_session()
        window = session.find_where({"window_name": project_name})
        if window:
            window.kill_window()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_tmux_manager.py -v
```
Expected: all 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/agent_manager/tmux_manager.py tests/test_tmux_manager.py
git commit -m "feat: tmux session and window manager"
```

---

## Task 4: Context Scanner

**Files:**
- Create: `src/agent_manager/context_scanner.py`
- Create: `tests/test_context_scanner.py`

Scans a project directory for context files (`.claude/plans/`, `.claude/`) and returns them sorted by modification time.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_context_scanner.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
python3 -m pytest tests/test_context_scanner.py -v
```
Expected: `ImportError` for `agent_manager.context_scanner`

- [ ] **Step 3: Implement context_scanner.py**

Create `src/agent_manager/context_scanner.py`:

```python
from __future__ import annotations
from pathlib import Path


SCAN_DIRS = [".claude/plans", ".claude/tasks", ".claude"]
EXTENSIONS = {".md", ".txt", ".yaml", ".yml"}


class ContextScanner:
    def __init__(self, project_path: Path | str):
        self.project_path = Path(project_path)

    def get_context_files(self) -> list[Path]:
        seen: set[Path] = set()
        files: list[Path] = []

        for rel_dir in SCAN_DIRS:
            scan_dir = self.project_path / rel_dir
            if not scan_dir.exists():
                continue
            for f in scan_dir.iterdir():
                if f.is_file() and f.suffix in EXTENSIONS and f not in seen:
                    seen.add(f)
                    files.append(f)

        return sorted(files, key=lambda f: f.stat().st_mtime, reverse=True)

    def has_context(self) -> bool:
        return len(self.get_context_files()) > 0
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
python3 -m pytest tests/test_context_scanner.py -v
```
Expected: all 6 tests PASS

- [ ] **Step 5: Commit**

```bash
git add src/agent_manager/context_scanner.py tests/test_context_scanner.py
git commit -m "feat: context scanner for .claude/ plans and tasks"
```

---

## Task 5: Project List Widget (Left Sidebar)

**Files:**
- Create: `src/agent_manager/widgets/project_list.py`

A Textual `ListView` widget that displays registered projects with a status indicator and emits a `ProjectSelected` message when a project is clicked or navigated to.

- [ ] **Step 1: Implement project_list.py**

Create `src/agent_manager/widgets/project_list.py`:

```python
from __future__ import annotations
from textual.app import ComposeResult
from textual.message import Message
from textual.widgets import ListView, ListItem, Label
from agent_manager.registry import Project


class ProjectList(ListView):
    class ProjectSelected(Message):
        def __init__(self, project: Project) -> None:
            super().__init__()
            self.project = project

    def __init__(self, projects: list[Project], running: set[str], **kwargs):
        super().__init__(**kwargs)
        self._projects = projects
        self._running = running

    def compose(self) -> ComposeResult:
        for project in self._projects:
            indicator = "● " if project.name in self._running else "○ "
            yield ListItem(Label(indicator + project.name), id=f"proj-{project.name}")

    def refresh_projects(self, projects: list[Project], running: set[str]):
        self._projects = projects
        self._running = running
        self.clear()
        for project in projects:
            indicator = "● " if project.name in running else "○ "
            self.append(ListItem(Label(indicator + project.name), id=f"proj-{project.name}"))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item_id = event.item.id or ""
        name = item_id.removeprefix("proj-")
        project = next((p for p in self._projects if p.name == name), None)
        if project:
            self.post_message(self.ProjectSelected(project))
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from agent_manager.widgets.project_list import ProjectList; print('ok')"
```
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_manager/widgets/project_list.py
git commit -m "feat: project list sidebar widget"
```

---

## Task 6: Context Panel Widget (Right Panel)

**Files:**
- Create: `src/agent_manager/widgets/context_panel.py`

A Textual widget that displays the content of context files for the selected project. Shows the most recently modified file by default, with a file list to switch between them.

- [ ] **Step 1: Implement context_panel.py**

Create `src/agent_manager/widgets/context_panel.py`:

```python
from __future__ import annotations
from pathlib import Path
from textual.app import ComposeResult
from textual.widgets import Static, Select
from textual.reactive import reactive
from agent_manager.context_scanner import ContextScanner


class ContextPanel(Static):
    current_file: reactive[Path | None] = reactive(None)

    def __init__(self, project_path: Path | str, **kwargs):
        super().__init__(**kwargs)
        self._project_path = Path(project_path)
        self._scanner = ContextScanner(self._project_path)
        self._files: list[Path] = []

    def compose(self) -> ComposeResult:
        yield Select([], id="file-select", prompt="No context files")
        yield Static("", id="file-content")

    def on_mount(self) -> None:
        self.refresh_content()

    def refresh_content(self):
        self._files = self._scanner.get_context_files()
        select = self.query_one("#file-select", Select)
        if not self._files:
            select.set_options([])
            self.query_one("#file-content", Static).update("No context files found.")
            return
        options = [(f.name, str(f)) for f in self._files]
        select.set_options(options)
        select.value = str(self._files[0])
        self._show_file(self._files[0])

    def _show_file(self, path: Path):
        content_widget = self.query_one("#file-content", Static)
        try:
            content_widget.update(path.read_text())
        except OSError:
            content_widget.update(f"Could not read {path.name}")

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.value and event.value != Select.BLANK:
            self._show_file(Path(str(event.value)))

    def switch_project(self, project_path: Path | str):
        self._project_path = Path(project_path)
        self._scanner = ContextScanner(self._project_path)
        self.refresh_content()
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from agent_manager.widgets.context_panel import ContextPanel; print('ok')"
```
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_manager/widgets/context_panel.py
git commit -m "feat: context panel widget for plans and tasks"
```

---

## Task 7: Session Pane Widget (Center Panel)

**Files:**
- Create: `src/agent_manager/widgets/session_pane.py`

The center panel. Since Textual cannot natively embed a live tmux pane, this widget shows the tmux pane's output by periodically capturing it via `libtmux` and rendering it as static text. Mouse input is handled by instructing the user to press a key to "focus" the pane, which switches the real tmux window.

- [ ] **Step 1: Implement session_pane.py**

Create `src/agent_manager/widgets/session_pane.py`:

```python
from __future__ import annotations
from textual.app import ComposeResult
from textual.widgets import Static
from textual.timer import Timer
from agent_manager.tmux_manager import TmuxManager


REFRESH_INTERVAL = 1.0  # seconds


class SessionPane(Static):
    def __init__(self, tmux: TmuxManager, **kwargs):
        super().__init__(**kwargs)
        self._tmux = tmux
        self._project_name: str | None = None
        self._timer: Timer | None = None

    def compose(self) -> ComposeResult:
        yield Static("No project selected.", id="pane-content")

    def on_mount(self) -> None:
        self._timer = self.set_interval(REFRESH_INTERVAL, self._refresh_pane)

    def switch_project(self, project_name: str, project_path: str):
        self._project_name = project_name
        self._tmux.get_or_create_window(project_name, project_path)
        self._refresh_pane()

    def _refresh_pane(self):
        if self._project_name is None:
            return
        content = self._capture_pane()
        self.query_one("#pane-content", Static).update(content)

    def _capture_pane(self) -> str:
        session = self._tmux.ensure_session()
        window = session.find_where({"window_name": self._project_name})
        if window is None:
            return f"No tmux window for '{self._project_name}'"
        result = window.attached_pane.cmd("capture-pane", "-p", "-e")
        return "\n".join(result.stdout) if result.stdout else "(empty)"

    def focus_tmux(self):
        if self._project_name:
            self._tmux.switch_to_window(self._project_name)
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from agent_manager.widgets.session_pane import SessionPane; print('ok')"
```
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_manager/widgets/session_pane.py
git commit -m "feat: session pane widget with tmux capture"
```

---

## Task 8: Main Textual App

**Files:**
- Create: `src/agent_manager/app.py`

Wires all widgets together. Handles keybindings (`o`, `d`, `c`, `q`, `?`), project switching, context panel auto-hide, and registry file watching.

- [ ] **Step 1: Implement app.py**

Create `src/agent_manager/app.py`:

```python
from __future__ import annotations
import sys
from pathlib import Path
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, Input
from textual.containers import Horizontal
from textual.screen import ModalScreen

from agent_manager.registry import Registry, Project, default_registry
from agent_manager.tmux_manager import TmuxManager
from agent_manager.context_scanner import ContextScanner
from agent_manager.widgets.project_list import ProjectList
from agent_manager.widgets.session_pane import SessionPane
from agent_manager.widgets.context_panel import ContextPanel


class OpenProjectScreen(ModalScreen):
    def compose(self) -> ComposeResult:
        yield Input(placeholder="Enter project path...", id="path-input")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value.strip())


class HelpScreen(ModalScreen):
    HELP = """
Keybindings:
  ↑ / ↓       Navigate project list
  Enter        Switch to selected project
  o            Open a new project
  d            Remove selected project
  c            Toggle context panel
  q            Quit
  ?            Show this help
  f            Focus the tmux session (switch tmux window)
"""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        from textual.widgets import Static
        yield Static(self.HELP)

    def on_key(self, event) -> None:
        self.dismiss()


class AgentManagerApp(App):
    CSS = """
    ProjectList {
        width: 24;
        border-right: solid $panel;
    }
    SessionPane {
        width: 1fr;
    }
    ContextPanel {
        width: 40;
        border-left: solid $panel;
        display: none;
    }
    ContextPanel.visible {
        display: block;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("o", "open_project", "Open project"),
        Binding("d", "remove_project", "Remove project"),
        Binding("c", "toggle_context", "Toggle context"),
        Binding("question_mark", "show_help", "Help"),
        Binding("f", "focus_tmux", "Focus tmux"),
    ]

    def __init__(self):
        super().__init__()
        self._registry = default_registry()
        self._tmux = TmuxManager()
        self._active_project: Project | None = None
        self._context_visible = False

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal():
            running = self._get_running()
            yield ProjectList(self._registry.projects, running, id="project-list")
            yield SessionPane(self._tmux, id="session-pane")
            yield ContextPanel(Path.home(), id="context-panel")
        yield Footer()

    def _get_running(self) -> set[str]:
        return {p.name for p in self._registry.projects if self._tmux.is_claude_running(p.name)}

    def on_project_list_project_selected(self, event: ProjectList.ProjectSelected) -> None:
        self._switch_to_project(event.project)

    def _switch_to_project(self, project: Project):
        self._active_project = project
        session_pane = self.query_one("#session-pane", SessionPane)
        session_pane.switch_project(project.name, project.path)

        context_panel = self.query_one("#context-panel", ContextPanel)
        context_panel.switch_project(project.path)
        scanner = ContextScanner(project.path)
        if self._context_visible and not scanner.has_context():
            self._context_visible = False
            context_panel.remove_class("visible")

    def action_open_project(self) -> None:
        def handle_path(path: str | None):
            if not path:
                return
            project = self._registry.add_project(path)
            self._tmux.get_or_create_window(project.name, project.path)
            self._refresh_sidebar()

        self.push_screen(OpenProjectScreen(), handle_path)

    def action_remove_project(self) -> None:
        if self._active_project:
            self._registry.remove_project(self._active_project.path)
            self._tmux.remove_window(self._active_project.name)
            self._active_project = None
            self._refresh_sidebar()

    def action_toggle_context(self) -> None:
        if not self._active_project:
            return
        scanner = ContextScanner(self._active_project.path)
        if not scanner.has_context():
            return
        self._context_visible = not self._context_visible
        panel = self.query_one("#context-panel", ContextPanel)
        if self._context_visible:
            panel.add_class("visible")
        else:
            panel.remove_class("visible")

    def action_show_help(self) -> None:
        self.push_screen(HelpScreen())

    def action_focus_tmux(self) -> None:
        self.query_one("#session-pane", SessionPane).focus_tmux()

    def _refresh_sidebar(self):
        running = self._get_running()
        self.query_one("#project-list", ProjectList).refresh_projects(
            self._registry.projects, running
        )

    def on_mount(self) -> None:
        self.set_interval(3.0, self._refresh_sidebar)
        if self._registry.projects:
            self._switch_to_project(self._registry.projects[0])


def main():
    app = AgentManagerApp()
    app.run()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify import**

```bash
python3 -c "from agent_manager.app import AgentManagerApp; print('ok')"
```
Expected: `ok`

- [ ] **Step 3: Commit**

```bash
git add src/agent_manager/app.py
git commit -m "feat: main Textual app with layout and keybindings"
```

---

## Task 9: CLI Entry Point (`am` script)

**Files:**
- Create: `am`

Shell script that either attaches to the existing `agent-manager` tmux session (launching it if needed) or registers a project via `am open <path>`.

- [ ] **Step 1: Create the `am` script**

Create `am`:

```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

launch_tui() {
    if tmux has-session -t agent-manager 2>/dev/null; then
        tmux attach-session -t agent-manager
    else
        tmux new-session -d -s agent-manager -x 220 -y 50
        tmux send-keys -t agent-manager "cd '$SCRIPT_DIR' && python3 -m agent_manager.app" Enter
        tmux attach-session -t agent-manager
    fi
}

open_project() {
    local path="$1"
    python3 -c "
import sys
sys.path.insert(0, '$SCRIPT_DIR/src')
from agent_manager.registry import default_registry
from agent_manager.tmux_manager import TmuxManager
r = default_registry()
p = r.add_project('$path')
t = TmuxManager()
t.get_or_create_window(p.name, p.path)
print(f'Registered: {p.name} ({p.path})')
"
}

case "${1:-}" in
    open)
        if [ -z "${2:-}" ]; then
            echo "Usage: am open <path>" >&2
            exit 1
        fi
        open_project "$2"
        ;;
    "")
        launch_tui
        ;;
    *)
        echo "Unknown command: $1" >&2
        echo "Usage: am [open <path>]" >&2
        exit 1
        ;;
esac
```

- [ ] **Step 2: Make it executable and verify**

```bash
chmod +x am
./am --help 2>&1 || true
python3 -c "
import sys; sys.path.insert(0, 'src')
from agent_manager.registry import default_registry
" && echo "import ok"
```
Expected: prints usage or "Unknown command" and "import ok"

- [ ] **Step 3: Commit**

```bash
git add am
git commit -m "feat: am CLI entry point for launching and registering projects"
```

---

## Task 10: Run All Tests & Smoke Test

- [ ] **Step 1: Run the full test suite**

```bash
cd /home/alejandro/work/agent-manager
python3 -m pytest tests/ -v
```
Expected: all tests PASS (registry: 6, tmux_manager: 4, context_scanner: 6 = 16 total)

- [ ] **Step 2: Smoke-test the app import chain**

```bash
PYTHONPATH=src python3 -c "
from agent_manager.registry import default_registry
from agent_manager.tmux_manager import TmuxManager
from agent_manager.context_scanner import ContextScanner
from agent_manager.widgets.project_list import ProjectList
from agent_manager.widgets.session_pane import SessionPane
from agent_manager.widgets.context_panel import ContextPanel
from agent_manager.app import AgentManagerApp
print('all imports ok')
"
```
Expected: `all imports ok`

- [ ] **Step 3: Final commit**

```bash
git add -A
git commit -m "chore: final wiring and smoke test passing"
```

---

## Setup Summary

After implementation, set up the `am` alias in your shell:

```bash
echo "alias am='/home/alejandro/work/agent-manager/am'" >> ~/.bashrc
source ~/.bashrc
```

Then:
- `am` — launches the agent manager TUI
- `am open /home/alejandro/work/bbWW` — registers a project and opens its Claude session
