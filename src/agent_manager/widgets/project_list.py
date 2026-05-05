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
        self._projects = list(projects)
        self._running_projects = running

    def compose(self) -> ComposeResult:
        for project in self._projects:
            indicator = "● " if project.name in self._running_projects else "○ "
            yield ListItem(Label(indicator + project.name))

    def refresh_projects(self, projects: list[Project], running: set[str]):
        self._projects = list(projects)
        self._running_projects = running
        # Rebuild labels in-place if count matches, otherwise repopulate
        items = self.query("ListItem").results(ListItem)
        item_list = list(items)
        if len(item_list) == len(projects):
            for item, project in zip(item_list, projects):
                indicator = "● " if project.name in running else "○ "
                item.query_one(Label).update(indicator + project.name)
        else:
            self.clear()
            for project in projects:
                indicator = "● " if project.name in running else "○ "
                self.append(ListItem(Label(indicator + project.name)))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        # Find index of selected item among siblings
        items = list(self.query("ListItem").results(ListItem))
        try:
            idx = items.index(event.item)
        except ValueError:
            return
        if 0 <= idx < len(self._projects):
            self.post_message(self.ProjectSelected(self._projects[idx]))
