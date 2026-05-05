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
