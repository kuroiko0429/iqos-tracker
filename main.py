import json
import os
import sys
import argparse
from datetime import datetime, timedelta
from textual.app import App, ComposeResult
from textual.containers import Vertical, Horizontal, ScrollableContainer
from textual.widgets import Header, Footer, Input, Label, Button, DataTable, TabbedContent, TabPane, Select
from textual.coordinate import Coordinate
from textual.binding import Binding
import db

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(BASE_DIR, 'iqos_brands.json')

# Default values for all settings
SETTING_DEFAULTS = {
    "pack_price":              "580",
    "daily_limit":             "0",
    "weekly_limit":            "0",
    "monthly_limit":           "0",
    "reduction_goal_percent":  "0",
    "notifications_enabled":   "1",
    "notifications_show_brand":"1",
    "default_period":          "all",
    "history_limit":           "50",
    "currency_symbol":         "¥",
    "auto_backup_days":        "0",
    "backup_dir":              "",
    "backup_max_count":        "10",
    "default_theme":           "gruvbox",
    "default_tab":             "register_tab",
}

def g(key):
    return db.get_setting(key, SETTING_DEFAULTS[key])

def send_notification(title, message, critical=False):
    if g("notifications_enabled") != "1":
        return
    urgency = "-u critical" if critical else "-u normal"
    m = message.replace("'", "\\'")
    t = title.replace("'", "\\'")
    try:
        os.system(f"notify-send {urgency} '{t}' '{m}'")
    except Exception:
        pass

def check_and_notify(brand_name):
    show_brand = g("notifications_show_brand") == "1"
    name_str   = brand_name if show_brand else "iQOS Pack"
    today  = db.get_today_count()
    week   = db.get_week_count()
    month  = db.get_month_count()
    daily_limit   = int(g("daily_limit"))
    weekly_limit  = int(g("weekly_limit"))
    monthly_limit = int(g("monthly_limit"))
    if daily_limit > 0 and today > daily_limit:
        send_notification("⚠️ iQOS Daily Limit Exceeded",
            f"Today: {today} packs (Limit: {daily_limit})", critical=True)
        return
    if weekly_limit > 0 and week > weekly_limit:
        send_notification("⚠️ iQOS Weekly Limit Exceeded",
            f"This week: {week} packs (Limit: {weekly_limit})", critical=True)
        return
    if monthly_limit > 0 and month > monthly_limit:
        send_notification("⚠️ iQOS Monthly Limit Exceeded",
            f"This month: {month} packs (Limit: {monthly_limit})", critical=True)
        return
    send_notification("iQOS Tracker", f"Registered: {name_str} (Pack #{today} today).")

def run_auto_backup_if_needed():
    days = int(g("auto_backup_days"))
    if days == 0:
        return
    backup_dir = g("backup_dir") or os.path.join(BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    marker = os.path.join(backup_dir, ".last_backup")
    do_backup = True
    if os.path.exists(marker):
        mtime = datetime.fromtimestamp(os.path.getmtime(marker))
        if (datetime.now() - mtime).days < days:
            do_backup = False
    if do_backup:
        ok, _ = db.backup_db(backup_dir)
        if ok:
            open(marker, 'w').close()
            max_count = int(g("backup_max_count"))
            db.auto_backup_rotate(backup_dir, max_count)

def generate_sparkline(counts):
    if not counts:
        return ""
    bars = " ▂▃▄▅▆▇█"
    max_val = max(counts)
    if max_val == 0:
        return " " * len(counts)
    return "".join(bars[int((c / max_val) * (len(bars) - 1))] for c in counts)


class VimDataTable(DataTable):
    BINDINGS = [
        Binding("j", "cursor_down",  "Down",  show=False),
        Binding("k", "cursor_up",    "Up",    show=False),
        Binding("h", "cursor_left",  "Left",  show=False),
        Binding("l", "cursor_right", "Right", show=False),
    ]


class IqosTrackerApp(App):
    CSS_PATH = os.path.join(BASE_DIR, "styles.tcss")
    BINDINGS = [
        ("q", "quit",                       "Quit"),
        ("t", "toggle_theme",               "Theme"),
        ("1", "switch_tab('register_tab')", "Register"),
        ("2", "switch_tab('stats_tab')",    "Stats"),
        ("3", "switch_tab('history_tab')",  "History"),
        ("4", "switch_tab('settings_tab')", "Settings"),
    ]

    def __init__(self):
        super().__init__()
        self.brands = {}
        self.load_brands()
        db.init_db()
        for key, val in SETTING_DEFAULTS.items():
            if not db.get_setting(key):
                db.set_setting(key, val)
        self.current_period = g("default_period")
        self.theme_classes = ["theme-gruvbox", "theme-nord", "theme-tokyonight"]
        theme_name = g("default_theme")
        cls = f"theme-{theme_name}"
        self.current_theme_idx = self.theme_classes.index(cls) if cls in self.theme_classes else 0
        run_auto_backup_if_needed()

    def load_brands(self):
        try:
            with open(JSON_PATH, 'r', encoding='utf-8') as f:
                self.brands = json.load(f)
        except Exception:
            self.brands = {}

    # ─── Compose ──────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(initial=g("default_tab")):

            # ── Register ──────────────────────────────────────────────────────
            with TabPane("Register Pack", id="register_tab"):
                yield Vertical(
                    Label("JAN Code:"),
                    Input(placeholder="Type JAN Code (e.g. 7622100832478)", id="jan_input"),
                    Label("Brand:"),
                    Label("", id="brand_name"),
                    Label("Pack Code (12 chars):"),
                    Input(placeholder="Type 12-digit Pack Code", id="pack_input", max_length=12),
                    Button("Register Pack", id="register_button", variant="primary"),
                    Label("", id="status_message"),
                )

            # ── Statistics ────────────────────────────────────────────────────
            with TabPane("Statistics", id="stats_tab"):
                yield Vertical(
                    Horizontal(
                        Button("All Time",   id="period_all",   variant="success"),
                        Button("Today",      id="period_today", variant="default"),
                        Button("This Week",  id="period_week",  variant="default"),
                        Button("This Month", id="period_month", variant="default"),
                        classes="period-buttons",
                    ),
                    Label("Total Spent: ¥0", id="total_spent", classes="cost-label"),
                    Label("Weekly Trend: ",  id="sparkline",   classes="sparkline-label"),
                    VimDataTable(id="stats_table"),
                )

            # ── History ───────────────────────────────────────────────────────
            with TabPane("History", id="history_tab"):
                yield Vertical(
                    Label("Recent Registrations (j/k to scroll, Delete to remove)"),
                    VimDataTable(id="history_table", cursor_type="row"),
                    Button("Delete Selected Pack", id="delete_history_button", variant="error"),
                    Label("", id="history_status"),
                )

            # ── Settings ──────────────────────────────────────────────────────
            with TabPane("Settings", id="settings_tab"):
                yield ScrollableContainer(
                    # 💰 Price
                    Label("─── 💰 Price ───────────────────────────", classes="settings-category"),
                    Label("Pack Price:"),
                    Input(placeholder="e.g. 580", id="s_pack_price"),
                    Label("Currency Symbol:"),
                    Input(placeholder="e.g. ¥ or $", id="s_currency_symbol"),

                    # 🚨 Limits
                    Label("─── 🚨 Consumption Limits ──────────────", classes="settings-category"),
                    Label("Daily Limit   (0 = disabled):"),
                    Input(placeholder="e.g. 1",  id="s_daily_limit"),
                    Label("Weekly Limit  (0 = disabled):"),
                    Input(placeholder="e.g. 5",  id="s_weekly_limit"),
                    Label("Monthly Limit (0 = disabled):"),
                    Input(placeholder="e.g. 20", id="s_monthly_limit"),
                    Label("Reduction Goal % (0 = disabled):"),
                    Input(placeholder="e.g. 10", id="s_reduction_goal_percent"),

                    # 🔔 Notifications
                    Label("─── 🔔 Notifications ───────────────────", classes="settings-category"),
                    Label("Enable Notifications:"),
                    Select(
                        [("On", "1"), ("Off", "0")],
                        id="s_notifications_enabled",
                        value=g("notifications_enabled"),
                    ),
                    Label("Show Brand Name in Notification:"),
                    Select(
                        [("Yes", "1"), ("No", "0")],
                        id="s_notifications_show_brand",
                        value=g("notifications_show_brand"),
                    ),

                    # 📊 Display
                    Label("─── 📊 Display ──────────────────────────", classes="settings-category"),
                    Label("Default Stats Period:"),
                    Select(
                        [("All Time","all"),("Today","today"),("This Week","week"),("This Month","month")],
                        id="s_default_period",
                        value=g("default_period"),
                    ),
                    Label("History Row Limit:"),
                    Input(placeholder="e.g. 50", id="s_history_limit"),

                    # 🎨 Theme / UI
                    Label("─── 🎨 Theme / UI ───────────────────────", classes="settings-category"),
                    Label("Default Theme:"),
                    Select(
                        [("Gruvbox","gruvbox"),("Nord","nord"),("TokyoNight","tokyonight")],
                        id="s_default_theme",
                        value=g("default_theme"),
                    ),
                    Label("Default Tab on Launch:"),
                    Select(
                        [("Register","register_tab"),("Statistics","stats_tab"),
                         ("History","history_tab"),("Settings","settings_tab")],
                        id="s_default_tab",
                        value=g("default_tab"),
                    ),

                    # 💾 Backup
                    Label("─── 💾 Backup ───────────────────────────", classes="settings-category"),
                    Label("Auto Backup Interval (days, 0 = disabled):"),
                    Input(placeholder="e.g. 7", id="s_auto_backup_days"),
                    Label("Backup Directory (blank = default):"),
                    Input(placeholder="e.g. /home/user/iqos-backups", id="s_backup_dir"),
                    Label("Max Backup Files to Keep:"),
                    Input(placeholder="e.g. 10", id="s_backup_max_count"),

                    Button("💾 Save All Settings", id="save_settings_button", variant="primary"),
                    Label("", id="settings_status"),
                )

        yield Footer()

    # ─── Actions ──────────────────────────────────────────────────────────────

    def action_switch_tab(self, tab_id: str) -> None:
        self.query_one(TabbedContent).active = tab_id

    def action_toggle_theme(self) -> None:
        self.screen.remove_class(self.theme_classes[self.current_theme_idx])
        self.current_theme_idx = (self.current_theme_idx + 1) % len(self.theme_classes)
        self.screen.add_class(self.theme_classes[self.current_theme_idx])

    # ─── Lifecycle ────────────────────────────────────────────────────────────

    def on_mount(self) -> None:
        self.screen.add_class(self.theme_classes[self.current_theme_idx])
        t = self.query_one("#stats_table", VimDataTable)
        if not t.columns:
            t.add_columns("Brand Name", "Count", "Bar Chart")
        h = self.query_one("#history_table", VimDataTable)
        if not h.columns:
            h.add_columns("ID", "Date", "JAN", "Brand", "Pack Code")
        self._load_settings_form()
        self._highlight_period_btn(self.current_period)

    def _load_settings_form(self):
        field_map = {
            "s_pack_price":             "pack_price",
            "s_currency_symbol":        "currency_symbol",
            "s_daily_limit":            "daily_limit",
            "s_weekly_limit":           "weekly_limit",
            "s_monthly_limit":          "monthly_limit",
            "s_reduction_goal_percent": "reduction_goal_percent",
            "s_history_limit":          "history_limit",
            "s_auto_backup_days":       "auto_backup_days",
            "s_backup_dir":             "backup_dir",
            "s_backup_max_count":       "backup_max_count",
        }
        for widget_id, key in field_map.items():
            self.query_one(f"#{widget_id}", Input).value = g(key)

    # ─── Tab switch ───────────────────────────────────────────────────────────

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        tab_id = event.tab.id
        if tab_id == "--content-tab-stats_tab":
            self.refresh_stats()
        elif tab_id == "--content-tab-history_tab":
            self.query_one("#history_status", Label).update("")
            self.refresh_history()
        elif tab_id == "--content-tab-settings_tab":
            self.query_one("#settings_status", Label).update("")
            self._load_settings_form()

    # ─── Input events ─────────────────────────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "jan_input":
            jan = event.value
            lbl = self.query_one("#brand_name", Label)
            if jan in self.brands:
                lbl.update(self.brands[jan])
            elif len(jan) >= 13:
                lbl.update("Unknown Brand")
            else:
                lbl.update("")

    # ─── Button events ────────────────────────────────────────────────────────

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "register_button":
            self.register_pack()
        elif bid == "save_settings_button":
            self.save_settings()
        elif bid in ("period_all", "period_today", "period_week", "period_month"):
            self.change_period(bid)
        elif bid == "delete_history_button":
            self.delete_selected_history()

    def change_period(self, button_id):
        mapping = {"period_all":"all","period_today":"today","period_week":"week","period_month":"month"}
        self.current_period = mapping.get(button_id, "all")
        self._highlight_period_btn(self.current_period)
        self.refresh_stats()

    def _highlight_period_btn(self, period):
        mapping = {"all":"period_all","today":"period_today","week":"period_week","month":"period_month"}
        for pid in ("period_all","period_today","period_week","period_month"):
            try:
                self.query_one(f"#{pid}", Button).variant = "default"
            except Exception:
                pass
        try:
            self.query_one(f"#{mapping.get(period,'period_all')}", Button).variant = "success"
        except Exception:
            pass

    # ─── Data refresh ─────────────────────────────────────────────────────────

    def refresh_stats(self):
        table = self.query_one("#stats_table", VimDataTable)
        table.clear()
        stats    = db.get_brand_stats(self.current_period)
        currency = g("currency_symbol")
        try:
            pack_price = int(g("pack_price"))
        except ValueError:
            pack_price = 0
        total_packs = sum(c for _, c in stats) if stats else 0
        total_spent = total_packs * pack_price
        self.query_one("#total_spent", Label).update(
            f"Total Spent ({self.current_period}): {currency}{total_spent:,}"
        )
        daily_data  = db.get_daily_counts(7)
        now         = datetime.now()
        counts_list = [daily_data.get((now - timedelta(days=i)).strftime('%Y-%m-%d'), 0) for i in range(6,-1,-1)]
        self.query_one("#sparkline", Label).update(f"Weekly Trend: {generate_sparkline(counts_list)}")
        if stats:
            max_count = max(c for _, c in stats)
            for brand, count in stats:
                bar = "█" * int((count / max_count) * 40) if max_count else "▏"
                table.add_row(brand, str(count), bar or "▏")

    def refresh_history(self):
        table = self.query_one("#history_table", VimDataTable)
        table.clear()
        try:
            limit = int(g("history_limit"))
        except ValueError:
            limit = 50
        for pack_id, jan, brand, code, dt in db.get_recent_packs(limit):
            table.add_row(str(pack_id), str(dt), str(jan), str(brand), str(code), key=str(pack_id))

    # ─── Register ─────────────────────────────────────────────────────────────

    def register_pack(self) -> None:
        jan_input  = self.query_one("#jan_input",  Input)
        pack_input = self.query_one("#pack_input", Input)
        status     = self.query_one("#status_message", Label)
        jan        = jan_input.value
        pack_code  = pack_input.value
        if jan not in self.brands:
            status.update("Error: Invalid or unknown JAN Code.")
            return
        if len(pack_code) != 12:
            status.update(f"Error: Pack code must be 12 chars (current: {len(pack_code)}).")
            return
        brand_name = self.brands[jan]
        if db.add_pack(jan, brand_name, pack_code):
            status.update(f"✅ Registered: {brand_name}")
            jan_input.value  = ""
            pack_input.value = ""
            self.query_one("#brand_name", Label).update("")
            pack_input.focus()
            self.refresh_stats()
            check_and_notify(brand_name)
        else:
            status.update("Error: This pack code is already registered.")

    # ─── Delete history ───────────────────────────────────────────────────────

    def delete_selected_history(self):
        table  = self.query_one("#history_table", VimDataTable)
        status = self.query_one("#history_status", Label)
        try:
            row_key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key
            pack_id_str = row_key.value
            if pack_id_str:
                db.delete_pack(int(pack_id_str))
                status.update(f"🗑️ Deleted pack ID {pack_id_str}.")
                self.refresh_history()
            else:
                status.update("Select a row first.")
        except Exception:
            status.update("Select a valid row first.")

    # ─── Save settings ────────────────────────────────────────────────────────

    def save_settings(self):
        status = self.query_one("#settings_status", Label)
        errors = []
        numeric_map = {
            "s_pack_price":             "pack_price",
            "s_daily_limit":            "daily_limit",
            "s_weekly_limit":           "weekly_limit",
            "s_monthly_limit":          "monthly_limit",
            "s_reduction_goal_percent": "reduction_goal_percent",
            "s_history_limit":          "history_limit",
            "s_auto_backup_days":       "auto_backup_days",
            "s_backup_max_count":       "backup_max_count",
        }
        for widget_id, key in numeric_map.items():
            val = self.query_one(f"#{widget_id}", Input).value
            if not val.isdigit():
                errors.append(f"{key} must be a number")
            else:
                db.set_setting(key, val)
        db.set_setting("currency_symbol", self.query_one("#s_currency_symbol", Input).value or "¥")
        db.set_setting("backup_dir",      self.query_one("#s_backup_dir",      Input).value)
        select_map = {
            "s_notifications_enabled":    "notifications_enabled",
            "s_notifications_show_brand": "notifications_show_brand",
            "s_default_period":           "default_period",
            "s_default_theme":            "default_theme",
            "s_default_tab":              "default_tab",
        }
        for widget_id, key in select_map.items():
            try:
                val = str(self.query_one(f"#{widget_id}", Select).value)
                if val != "Select.BLANK":
                    db.set_setting(key, val)
            except Exception:
                pass
        if errors:
            status.update("⚠️ Errors: " + ", ".join(errors))
        else:
            status.update("✅ All settings saved!")
            new_class = f"theme-{g('default_theme')}"
            if new_class in self.theme_classes:
                self.screen.remove_class(self.theme_classes[self.current_theme_idx])
                self.current_theme_idx = self.theme_classes.index(new_class)
                self.screen.add_class(new_class)
            self.refresh_stats()


# ─── CLI Helpers ──────────────────────────────────────────────────────────────

def cli_add_pack(jan, code):
    db.init_db()
    for key, val in SETTING_DEFAULTS.items():
        if not db.get_setting(key):
            db.set_setting(key, val)
    brands = {}
    try:
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            brands = json.load(f)
    except Exception:
        pass
    if jan not in brands:
        print(f"Error: JAN code {jan} not found.")
        sys.exit(1)
    if len(code) != 12:
        print(f"Error: Pack code must be 12 chars (got {len(code)}).")
        sys.exit(1)
    brand_name = brands[jan]
    if db.add_pack(jan, brand_name, code):
        print(f"Registered: {brand_name} ({code})")
        check_and_notify(brand_name)
        sys.exit(0)
    else:
        print(f"Error: Code {code} already registered.")
        sys.exit(1)

def cli_stats(as_json=False):
    db.init_db()
    stats    = db.get_brand_stats("all")
    currency = g("currency_symbol")
    try:
        pack_price = int(g("pack_price"))
    except ValueError:
        pack_price = 0
    total_packs = sum(c for _, c in stats) if stats else 0
    total_spent = total_packs * pack_price
    if as_json:
        print(json.dumps({
            "total_packs": total_packs,
            "total_spent": total_spent,
            "currency":    currency,
            "brands":      [{"brand": b, "count": c} for b, c in stats]
        }, ensure_ascii=False, indent=2))
    else:
        print(f"Total iQOS Packs: {total_packs}")
        print(f"Total Spent: {currency}{total_spent:,}")
        for b, c in stats:
            print(f"  {b}: {c}")

def cli_autocomplete():
    try:
        with open(JSON_PATH, 'r', encoding='utf-8') as f:
            brands = json.load(f)
        for jan in brands.keys():
            print(jan)
    except Exception:
        pass

def cli_backup():
    db.init_db()
    backup_dir = g("backup_dir") or None
    ok, msg = db.backup_db(backup_dir)
    if ok:
        max_count  = int(g("backup_max_count"))
        target_dir = backup_dir or os.path.join(BASE_DIR, "backups")
        db.auto_backup_rotate(target_dir, max_count)
        print(f"Backup saved: {msg}")
        sys.exit(0)
    else:
        print(f"Backup failed: {msg}")
        sys.exit(1)

def cli_install():
    import shutil
    import subprocess
    home      = os.path.expanduser("~")
    local_bin = os.path.join(home, ".local", "bin")
    share_dir = os.path.join(home, ".local", "share", "iqos-tracker")
    os.makedirs(local_bin, exist_ok=True)
    os.makedirs(share_dir, exist_ok=True)
    files_to_copy = ["main.py", "db.py", "styles.tcss", "iqos_brands.json",
                     "iqos-completion.zsh", "_iqos", "requirements.txt"]
    for file in files_to_copy:
        src = os.path.join(BASE_DIR, file)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(share_dir, file))
    db_src = os.path.join(BASE_DIR, "packs.db")
    if os.path.exists(db_src):
        shutil.copy2(db_src, os.path.join(share_dir, "packs.db"))
        print("Migrated existing packs.db!")
    backups_src  = os.path.join(BASE_DIR, "backups")
    backups_dest = os.path.join(share_dir, "backups")
    if os.path.exists(backups_src) and not os.path.exists(backups_dest):
        shutil.copytree(backups_src, backups_dest)
    print(f"Files copied to {share_dir}. Setting up isolated environment...")
    venv_dir = os.path.join(share_dir, ".venv")
    subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)
    venv_pip = os.path.join(venv_dir, "bin", "pip")
    subprocess.run([venv_pip, "install", "textual"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    script_path = os.path.join(local_bin, "iqos")
    venv_python = os.path.join(venv_dir, "bin", "python")
    target_main = os.path.join(share_dir, "main.py")
    with open(script_path, "w") as f:
        f.write(f"#!/bin/bash\n{venv_python} {target_main} \"$@\"\n")
    os.chmod(script_path, 0o755)
    print(f"Installed at: {script_path}")
    print("You can delete this cloned repo — app is self-contained in ~/.local!")
    print(f"""
For Zsh autocomplete, add to ~/.zshrc (BEFORE compinit):
   fpath=(~/.local/share/iqos-tracker $fpath)
   autoload -Uz compinit
   compinit
""")


# ─── Entry Point ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="iQOS Tracker — TUI & CLI",
        epilog="Run without arguments to launch the TUI."
    )
    sub = parser.add_subparsers(dest="command")
    add_p = sub.add_parser("add",    help="Register a pack (background)")
    add_p.add_argument("jan_code")
    add_p.add_argument("pack_code")
    stats_p = sub.add_parser("stats", help="Show statistics")
    stats_p.add_argument("--json", action="store_true")
    sub.add_parser("install",      help="Install to ~/.local")
    sub.add_parser("backup",       help="Backup the database")
    sub.add_parser("_autocomplete", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.command == "add":
        cli_add_pack(args.jan_code, args.pack_code)
    elif args.command == "stats":
        cli_stats(args.json)
    elif args.command == "_autocomplete":
        cli_autocomplete()
    elif args.command == "backup":
        cli_backup()
    elif args.command == "install":
        cli_install()
    else:
        app = IqosTrackerApp()
        app.run()
