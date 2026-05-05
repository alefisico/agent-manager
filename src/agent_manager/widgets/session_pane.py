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

    def on_unmount(self) -> None:
        if self._timer:
            self._timer.stop()

    def focus_tmux(self):
        if self._project_name:
            self._tmux.switch_to_window(self._project_name)
