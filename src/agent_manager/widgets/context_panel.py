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
        from rich.text import Text
        content_widget = self.query_one("#file-content", Static)
        try:
            content_widget.update(Text(path.read_text()))
        except OSError:
            content_widget.update(Text(f"Could not read {path.name}"))

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.value and event.value != Select.BLANK:
            self._show_file(Path(str(event.value)))

    def switch_project(self, project_path: Path | str):
        self._project_path = Path(project_path)
        self._scanner = ContextScanner(self._project_path)
        self.refresh_content()
