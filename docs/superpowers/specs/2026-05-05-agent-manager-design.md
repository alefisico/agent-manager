# Agent Manager — Design Spec

**Date:** 2026-05-05

## Overview

A tmux-based terminal dashboard for managing multiple Claude Code sessions across projects. Built as a Python Textual TUI running inside a dedicated `agent-manager` tmux session. Replaces the current workflow of opening a separate VS Code window per project.

## Architecture

- The manager runs as a persistent `agent-manager` tmux session. Attach with `tmux attach -t agent-manager` or a shell alias `am`.
- Each registered project gets its own tmux window with a Claude Code session running in that project's directory.
- The TUI is a Python app using the [Textual](https://github.com/Textualize/textual) framework.
- A CLI companion command `am open <path>` registers a project and creates its tmux window. All operations are also available from within the TUI itself.
- File editing is done in VS Code (`code <file>`), which reuses the existing VS Code window without interruption.

## Layout

Three-column layout:

### Left Sidebar — Project List
- Lists all registered projects by name.
- Shows a status indicator per project (e.g. whether Claude is running in that window).
- Mouse-clickable and keyboard-navigable (`↑`/`↓` + `Enter`).
- Selecting a project updates both the center and right panels to show only that project's data.

### Center Panel — Claude Session
- Embeds the selected project's tmux window, showing the live Claude Code session.
- Mouse interaction inside this panel uses tmux mouse mode (scrolling, clicking within Claude's UI).
- Switches instantly when a different project is selected.

### Right Panel — Context Panel (optional)
- Toggleable with `c`. Hidden by default.
- Auto-hides if the selected project has no relevant context files.
- If visible and the user switches to a project with no context files, it auto-hides.
- Shows, for the selected project:
  - **Plans/specs**: markdown files found under `docs/superpowers/specs/` and `.claude/`, sorted by most recently modified.
  - **Subagent activity**: task/plan files written by Claude Code to disk (e.g. `.claude/tasks/`), if present.
- Auto-refreshes every few seconds.

## Project Registry

Projects are stored in `~/.config/agent-manager/projects.yaml`:

```yaml
projects:
  - name: bbWW
    path: /home/alejandro/work/bbWW
    added: 2026-05-05
  - name: HH4b
    path: /home/alejandro/work/HH4b
    added: 2026-05-05
```

- The TUI watches `projects.yaml` for changes and updates the sidebar live without restart.
- Projects are registered by opening a folder — the folder root is the project (includes `.claude/` and source code).
- Registering a project also creates a tmux window for it with Claude Code running.

## Keybindings

| Key | Action |
|-----|--------|
| `↑` / `↓` or mouse click | Navigate project list |
| `Enter` | Switch to selected project |
| `o` | Open a new project (path input dialog) |
| `d` | Remove selected project from registry (does not delete files) |
| `c` | Toggle context panel |
| `q` | Quit the manager |
| `?` | Show help overlay |

## CLI Companion

```bash
am open <path>   # Register a folder as a project and open its Claude session
am               # Attach to the agent-manager tmux session (or launch it)
```

All CLI operations are also accessible from within the TUI.

## Dependencies

- Python 3.11+
- `textual` — TUI framework
- `tmux` — session and window management
- `pyyaml` — project registry parsing
- `watchdog` — file watching for live registry and context panel updates

## Out of Scope

- File tree browser (VS Code's explorer handles this)
- Raw Claude output log tail (not needed; context panel covers plans/subagent activity)
- Multi-user or remote session support
