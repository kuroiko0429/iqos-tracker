# iQOS Tracker Ultimate

The ultimate iQOS consumption tracking TUI + CLI tool, built for terminal enthusiasts.

Built with Python and Textual. Vim-like keybindings, Waybar JSON output, Zsh tab completion — all the hacker essentials.

---

## Features

- **Interactive TUI (Textual)**
  - Just run `iqos` to launch a beautiful dashboard.
  - **Vim-like navigation**: scroll with `j`/`k`, move left/right with `h`/`l`, switch tabs instantly with `1`–`4`.
  - **Theme hot-swap**: press `t` to cycle through `Gruvbox` → `Nord` → `TokyoNight` without restarting.
  - **Stats period filter**: switch between All Time / Today / This Week / This Month with buttons.
  - **Delete from history**: select any row in the History tab and delete that pack registration.

- **SQLite3 storage with duplicate prevention**
  - Pack codes are stored with a UNIQUE constraint — scanning the same 12-digit code twice is blocked completely.

- **Notifications**
  - Desktop notification via `notify-send` on successful registration.
  - Critical alert when daily, weekly, or monthly consumption limit is exceeded.

- **Linux / terminal-first extras**
  - **Sparkline trend graph**: visualizes 7-day consumption history as `▂▃▅▆▇█` in the stats tab.
  - **JSON export**: `iqos stats --json` outputs pure JSON for Waybar, Polybar, `jq`, etc.
  - **Zsh TAB completion**: add `_iqos` to `fpath` and JAN codes auto-complete from the brand database.
  - **Auto-backup**: automatically backs up `packs.db` on a configurable interval with rotation.

---

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/kuroiko0429/iqos-tracker.git
   cd iqos-tracker
   ```

2. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Install globally:**
   ```bash
   python main.py install
   ```
   > Sets up the app and a dedicated venv under `~/.local/share/iqos-tracker/`, then creates `~/.local/bin/iqos` as the launcher. After installation, the cloned folder can be deleted. Run `iqos` from anywhere.

---

## Zsh Auto-completion

Add the following to `~/.zshrc` **before** `compinit`:

```bash
fpath=(~/.local/share/iqos-tracker $fpath)
autoload -Uz compinit
compinit
```

After `source ~/.zshrc`, try `iqos add <TAB>` — JAN codes will auto-complete from the brand database.

---

## Usage

### TUI mode

```bash
iqos
```

#### Keybindings

| Key | Action |
| :--- | :--- |
| `1` | Register tab |
| `2` | Statistics tab |
| `3` | History tab |
| `4` | Settings tab |
| `t` | Cycle theme (Gruvbox / Nord / TokyoNight) |
| `j` / `k` | Scroll down / up |
| `h` / `l` | Move left / right |
| `q` | Quit |

### CLI mode

```bash
# Register a new pack
iqos add <13-digit JAN code> <12-digit pack code>

# View statistics
iqos stats

# JSON output for Waybar / jq
iqos stats --json | jq '.total_spent'

# Backup the database
iqos backup
```

---

## Settings (Settings tab)

All settings are configurable from the TUI Settings tab:

| Setting | Description |
| :--- | :--- |
| Pack Price / Currency Symbol | Price per pack and currency symbol |
| Daily / Weekly / Monthly Limit | Consumption limits (0 = disabled) |
| Reduction Goal % | Reduction target (0 = disabled) |
| Notifications | Enable/disable; show brand name in notification |
| Default Stats Period | Default period on launch |
| History Row Limit | Max rows shown in History tab |
| Default Theme / Tab | Startup theme and tab |
| Auto Backup Interval | Days between auto-backups (0 = disabled) |
| Max Backup Files | Maximum number of backup files to keep |

---

## Project Structure

| File | Description |
| :--- | :--- |
| `main.py` | App entry point — TUI and CLI parser |
| `db.py` | SQLite3 operations, aggregation queries, backup |
| `iqos_brands.json` | JAN code → brand name dictionary |
| `styles.tcss` | Textual CSS for Gruvbox / Nord / TokyoNight themes |
| `iqos-completion.zsh` / `_iqos` | Zsh auto-completion scripts |

---

## License

MIT
