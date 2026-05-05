from __future__ import annotations
from textual.app import ComposeResult
from textual.widgets import Static
from textual.timer import Timer
from agent_manager.tmux_manager import TmuxManager


REFRESH_INTERVAL = 1.0  # seconds


class SessionPane(Static):
    can_focus = False

    def __init__(self, tmux: TmuxManager, **kwargs):
        super().__init__(**kwargs)
        self._tmux = tmux
        self._project_name: str | None = None
        self._timer: Timer | None = None

    def compose(self) -> ComposeResult:
        yield Static("No project selected.", id="pane-content")

    def on_mount(self) -> None:
        self._timer = self.set_interval(REFRESH_INTERVAL, self._refresh_pane)

    def switch_project(self, project_name: str):
        self._project_name = project_name
        self._refresh_pane()

    def _refresh_pane(self):
        if self._project_name is None:
            return
        content = self._capture_pane()
        self.query_one("#pane-content", Static).update(content)

    def _capture_pane(self):
        from rich.text import Text
        window = self._tmux._get_window(self._project_name)
        if window is None:
            return f"No tmux window for '{self._project_name}'"
        result = window.active_pane.cmd("capture-pane", "-p", "-e")
        raw = "\n".join(result.stdout) if result.stdout else "(empty)"
        return Text.from_ansi(raw)

    def on_unmount(self) -> None:
        if self._timer:
            self._timer.stop()

    def focus_tmux(self):
        if self._project_name:
            self._tmux.switch_to_window(self._project_name)
