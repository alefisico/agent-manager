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

    @staticmethod
    def _item_id(project: Project) -> str:
        return f"proj-{abs(hash(project.path))}"

    def compose(self) -> ComposeResult:
        for project in self._projects:
            indicator = "● " if project.name in self._running else "○ "
            yield ListItem(Label(indicator + project.name), id=self._item_id(project))

    def refresh_projects(self, projects: list[Project], running: set[str]):
        self._projects = projects
        self._running = running
        self.clear()
        for project in projects:
            indicator = "● " if project.name in running else "○ "
            self.append(ListItem(Label(indicator + project.name), id=self._item_id(project)))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item_id = event.item.id or ""
        project = next((p for p in self._projects if self._item_id(p) == item_id), None)
        if project:
            self.post_message(self.ProjectSelected(project))
