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
        for rel_dir in SCAN_DIRS:
            scan_dir = self.project_path / rel_dir
            if scan_dir.exists():
                for f in scan_dir.iterdir():
                    if f.is_file() and f.suffix in EXTENSIONS:
                        return True
        return False
