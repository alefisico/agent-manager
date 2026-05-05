from __future__ import annotations
from pathlib import Path
import subprocess
import libtmux


SESSION_NAME = "agent-manager"
RIGHT_PANE_TARGET = f"{SESSION_NAME}:0.1"


class TmuxManager:
    def __init__(self):
        self._server = libtmux.Server()
        # Maps project_name -> pane_id of its live claude pane
        self._project_pane: dict[str, str] = {}
        # Tracks which project is currently displayed in the right slot
        self._current_project: str | None = None

    def ensure_session(self) -> libtmux.Session:
        session = self._server.sessions.get(session_name=SESSION_NAME, default=None)
        if session is None:
            session = self._server.new_session(
                session_name=SESSION_NAME,
                start_directory=str(Path.home()),
            )
        return session

    def _get_window(self, project_name: str) -> libtmux.Window | None:
        session = self.ensure_session()
        return session.windows.get(window_name=project_name, default=None)

    def _right_pane_id(self) -> str | None:
        """Get the current pane ID sitting in the right display slot."""
        result = subprocess.run(
            ["tmux", "display-message", "-t", RIGHT_PANE_TARGET, "-p", "#{pane_id}"],
            capture_output=True, text=True,
        )
        pane_id = result.stdout.strip()
        return pane_id if pane_id else None

    def ensure_project_window(self, project_name: str, project_path: str) -> None:
        """Create a background window with claude if it doesn't exist yet."""
        if project_name in self._project_pane:
            return
        window = self._get_window(project_name)
        if window is None:
            session = self.ensure_session()
            window = session.new_window(
                window_name=project_name,
                start_directory=project_path,
                attach=False,
            )
        self._project_pane[project_name] = window.active_pane.pane_id

    def show_project(self, project_name: str) -> None:
        """Swap the project's pane into the right display slot."""
        if project_name not in self._project_pane:
            return

        project_pane_id = self._project_pane[project_name]
        right_pane_id = self._right_pane_id()
        if right_pane_id is None:
            return

        # If this project is already displayed, do nothing
        if project_pane_id == right_pane_id:
            return

        # The pane currently in the right slot will move to the project window —
        # update whichever project owns it so we track it correctly
        if self._current_project and self._current_project != project_name:
            self._project_pane[self._current_project] = right_pane_id

        subprocess.run(
            ["tmux", "swap-pane", "-s", project_pane_id, "-t", RIGHT_PANE_TARGET],
            stderr=subprocess.DEVNULL,
        )
        self._current_project = project_name

    def remove_project_window(self, project_name: str) -> None:
        pane_id = self._project_pane.pop(project_name, None)
        if self._current_project == project_name:
            self._current_project = None
        window = self._get_window(project_name)
        if window:
            window.kill()

    def is_active(self, project_name: str) -> bool:
        """True if the project pane is running something other than a bare shell."""
        try:
            pane_id = self._project_pane.get(project_name)
            if pane_id is None:
                return False
            result = subprocess.run(
                ["tmux", "display-message", "-t", pane_id, "-p", "#{pane_current_command}"],
                capture_output=True, text=True,
            )
            cmd = result.stdout.strip().lower()
            return bool(cmd) and cmd not in ("bash", "zsh", "sh", "fish")
        except Exception:
            return False
