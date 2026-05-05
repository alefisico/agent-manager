# agent-manager

A terminal-based project manager for AI coding sessions. Manage multiple projects in a split-pane tmux layout — left panel shows your projects, right panel is a real interactive terminal for the selected project.

## What it does

- Keeps a registry of your projects (`~/.config/agent-manager/projects.yaml`)
- Opens a split tmux session: project list on the left, interactive terminal on the right
- Switching projects swaps the right pane to that project's persistent shell session
- Each project session stays alive in the background when you switch away
- Start whatever AI assistant you want manually (`claude`, `gemini`, etc.)

## Requirements

- Python 3.10+
- tmux
- fzf

## Installation

```bash
git clone <repo>
cd agent-manager
python3 -m venv venv
venv/bin/pip install -e .
```

## Usage

```bash
./am          # launch (or reattach if already running)
```

### Keybindings (left panel)

| Key | Action |
|-----|--------|
| `↑` / `↓` | Navigate projects |
| `Enter` | Switch to selected project |
| `o` | Add a new project (fzf directory picker) |
| `d` | Remove selected project |
| `c` | Toggle context panel (shows `.claude/` files) |
| `?` | Help |
| `q` | Quit and close session |

### Tmux

| Key | Action |
|-----|--------|
| `Ctrl+b d` | Detach (session keeps running) |
| `Ctrl+b ←/→` | Switch between left and right pane |
| Click | Mouse enabled by default |

## Project structure

```
am                          # launcher script
bin/                        # registry helpers
src/agent_manager/
  app.py                    # Textual TUI (left panel)
  tmux_manager.py           # tmux session/pane management
  registry.py               # project registry (YAML)
  context_scanner.py        # scans .claude/ for context files
  widgets/
    project_list.py         # project list widget
    context_panel.py        # context file viewer
```
