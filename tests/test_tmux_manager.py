import pytest
import libtmux
from unittest.mock import MagicMock, patch
from agent_manager.tmux_manager import TmuxManager


def test_ensure_session_creates_if_missing():
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_server.find_where.return_value = None
        mock_session = MagicMock()
        mock_server.new_session.return_value = mock_session

        mgr = TmuxManager()
        session = mgr.ensure_session()

        mock_server.new_session.assert_called_once_with(
            session_name="agent-manager",
            start_directory=str(__import__("pathlib").Path.home()),
        )


def test_get_or_create_window_creates_new(tmp_path):
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_session.find_where.return_value = None
        mock_window = MagicMock()
        mock_session.new_window.return_value = mock_window

        mgr = TmuxManager()
        window = mgr.get_or_create_window("myproject", str(tmp_path))

        mock_session.new_window.assert_called_once()


def test_get_or_create_window_reuses_existing(tmp_path):
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_window = MagicMock()
        mock_session.find_where.return_value = mock_window

        mgr = TmuxManager()
        window = mgr.get_or_create_window("myproject", str(tmp_path))

        mock_session.new_window.assert_not_called()
        assert window == mock_window


def test_is_claude_running_checks_pane_content():
    with patch("agent_manager.tmux_manager.libtmux.Server") as MockServer:
        mock_server = MagicMock()
        MockServer.return_value = mock_server
        mock_session = MagicMock()
        mock_server.find_where.return_value = mock_session
        mock_window = MagicMock()
        mock_session.find_where.return_value = mock_window
        mock_pane = MagicMock()
        mock_window.attached_pane = mock_pane
        mock_pane.cmd.return_value.stdout = ["claude"]

        mgr = TmuxManager()
        assert mgr.is_claude_running("myproject") is True
