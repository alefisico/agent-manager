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
