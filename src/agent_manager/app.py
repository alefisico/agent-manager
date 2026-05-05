from __future__ import annotations
import subprocess
from pathlib import Path
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, Static
from textual.screen import ModalScreen

from agent_manager.registry import Project, default_registry
from agent_manager.tmux_manager import TmuxManager
from agent_manager.context_scanner import ContextScanner
from agent_manager.widgets.project_list import ProjectList
from agent_manager.widgets.context_panel import ContextPanel



class HelpScreen(ModalScreen):
    HELP = """
Keybindings:
  ↑ / ↓       Navigate project list
  Enter        Switch to selected project
  o            Add a new project
  d            Remove selected project
  c            Toggle context panel
  ?            Show this help
  q            Quit
"""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield Static(self.HELP)

    def on_key(self, event) -> None:
        self.dismiss()


class AgentManagerApp(App):
    CSS = """
    ProjectList {
        width: 1fr;
    }
    ContextPanel {
        width: 1fr;
        border-top: solid $panel;
        display: none;
    }
    ContextPanel.visible {
        display: block;
    }
    #status {
        height: 1;
        background: $panel;
        color: $text-muted;
        padding: 0 1;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("o", "open_project", "Add project"),
        Binding("d", "remove_project", "Remove project"),
        Binding("c", "toggle_context", "Toggle context"),
        Binding("question_mark", "show_help", "Help"),
    ]

    def __init__(self):
        super().__init__()
        self._project_registry = default_registry()
        self._tmux = TmuxManager()
        self._active_project: Project | None = None
        self._context_visible = False

    def compose(self) -> ComposeResult:
        yield Header()
        running = self._get_running()
        yield ProjectList(self._project_registry.projects, running, id="project-list")
        yield Static("No project selected", id="status")
        yield ContextPanel(Path.home(), id="context-panel")
        yield Footer()

    def _get_running(self) -> set[str]:
        running = set()
        for p in self._project_registry.projects:
            try:
                if self._tmux.is_active(p.name):
                    running.add(p.name)
            except Exception:
                pass
        return running

    def on_project_list_project_selected(self, event: ProjectList.ProjectSelected) -> None:
        self._switch_to_project(event.project)

    def _switch_project_pane(self, project: Project) -> None:
        self._tmux.show_project(project.name)

    def _switch_to_project(self, project: Project):
        self._active_project = project
        self.query_one("#status", Static).update(f"● {project.name}  {project.path}")
        self._switch_project_pane(project)

        context_panel = self.query_one("#context-panel", ContextPanel)
        context_panel.switch_project(project.path)
        scanner = ContextScanner(project.path)
        if self._context_visible and not scanner.has_context():
            self._context_visible = False
            context_panel.remove_class("visible")

    def action_open_project(self) -> None:
        def pick_with_fzf() -> str | None:
            try:
                find = subprocess.Popen(
                    ["find", str(Path.home()), "-maxdepth", "4", "-type", "d",
                     "-not", "-path", "*/.*"],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                result = subprocess.run(
                    ["fzf", "--prompt=Select project folder> ", "--preview=ls {}"],
                    stdin=find.stdout,
                    stdout=subprocess.PIPE,
                    text=True,
                )
                find.wait()
                return result.stdout.strip() or None
            except (subprocess.SubprocessError, FileNotFoundError):
                return None

        with self.suspend():
            path = pick_with_fzf()

        if path:
            project = self._project_registry.add_project(path)
            self._tmux.ensure_project_window(project.name, project.path)
            self._refresh_sidebar()
            self._switch_to_project(project)

    def action_remove_project(self) -> None:
        if not self._active_project:
            return
        self._project_registry.remove_project(self._active_project.path)
        self._tmux.remove_project_window(self._active_project.name)
        self._active_project = None
        self._context_visible = False
        self.query_one("#context-panel", ContextPanel).remove_class("visible")
        self.query_one("#status", Static).update("No project selected")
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

    def _refresh_sidebar(self):
        running = self._get_running()
        self.query_one("#project-list", ProjectList).refresh_projects(
            self._project_registry.projects, running
        )

    def on_mount(self) -> None:
        self.set_interval(5.0, self._refresh_sidebar)
        for project in self._project_registry.projects:
            self._tmux.ensure_project_window(project.name, project.path)
        if self._project_registry.projects:
            self._switch_to_project(self._project_registry.projects[0])


def main():
    app = AgentManagerApp()
    app.run()


if __name__ == "__main__":
    main()
