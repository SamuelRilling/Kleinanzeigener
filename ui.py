"""The app's main window (stdlib tkinter): every search.toml setting in one table, Run search
and Re-evaluate saved run, and the saved runs below. A job opens an output window (ui_run),
its end the results window (ui_window); double-click a saved run to open it again."""
import json
import logging
import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import config
import deals
from ui_run import RunWindow
from ui_settings import SettingsTable
from ui_window import ResultsWindow

NOISY_LOGGERS = ("httpx", "mcp", "main", "kleinanzeigen", "FastMCP")
RUN_COLUMNS = (("when", "Date / time", 130), ("kind", "Kind", 250), ("listings", "Listings", 70),
               ("passing", "Passing", 70), ("top", "Top pick", 520))
ERROR_COLOR, OK_COLOR, NOTE_COLOR = "#b00020", "#1b5e20", "#555"


def run_stats(folder: Path) -> dict:
    try:
        return json.loads((folder / "run.json").read_text(encoding="utf-8")).get("stats", {})
    except (OSError, ValueError):
        return {}


def run_info(folder: Path) -> tuple:
    """(when, kind, listings, passing, top pick) of a saved run, for the list."""
    name = folder.name
    when = f"{name[:10]} {name[11:13]}:{name[13:15]}"
    stats = run_stats(folder)
    kind = f"re-evaluation of {stats['review_of']}" if stats.get("review_of") else "search"
    passing, top = 0, "—"
    try:
        with (folder / "listings.jsonl").open(encoding="utf-8") as f:
            for line in f:                      # passing listings come first in the file
                r = json.loads(line)
                if r["reject"]:
                    break
                passing += 1
                if top == "—" and r["track"] == "pc" and r.get("featured"):
                    top = f"{r['ask']:g} € · {r['title']}"
    except (OSError, ValueError, KeyError):
        return when, kind, "?", "?", "unreadable run"
    return when, kind, stats.get("unique", "?"), passing, top


def last_search_requests() -> int:
    """Search requests of the newest saved search: the estimate for the next one."""
    return next((n for n in (run_stats(p).get("requests", 0) for p in deals.list_runs()) if n), 0)


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Kleinanzeigen PC search")
        self.geometry("1100x780")
        self.minsize(1040, 600)
        self.infos: dict[str, tuple] = {}       # run folder name -> its row, read once
        bar = ttk.Frame(self, padding=(8, 8, 8, 4))
        bar.pack(fill="x")
        self.run_btn = ttk.Button(bar, text="Run search", command=self.run_search)
        self.run_btn.pack(side="left")
        self.review_btn = ttk.Button(bar, text="Re-evaluate saved run", command=self.reevaluate)
        self.review_btn.pack(side="left", padx=6)
        ttk.Button(bar, text="Save settings", command=self.save).pack(side="left", padx=(18, 0))
        ttk.Button(bar, text="Undo changes", command=self.reload_settings).pack(side="left", padx=6)
        ttk.Button(bar, text="Open search.toml", command=lambda: os.startfile(config.DEFAULT_FILE)).pack(side="right")
        self.msg = ttk.Label(self, wraplength=1060, justify="left", padding=(8, 0))
        self.msg.pack(anchor="w")
        panes = ttk.PanedWindow(self, orient="vertical")
        panes.pack(fill="both", expand=True, padx=8, pady=8)
        self.settings = SettingsTable(panes)
        panes.add(self.settings, weight=3)
        runs = ttk.LabelFrame(panes, text="Saved runs — double-click opens the results; select one to re-evaluate "
                                          "(none selected: the newest)", padding=6)
        self.runs = ttk.Treeview(runs, columns=[c for c, *_ in RUN_COLUMNS], show="headings", height=7,
                                 selectmode="browse")
        for col, title, width in RUN_COLUMNS:
            self.runs.heading(col, text=title)
            self.runs.column(col, width=width, stretch=col == "top")
        scroll = ttk.Scrollbar(runs, orient="vertical", command=self.runs.yview)
        self.runs.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.runs.pack(side="left", fill="both", expand=True)
        self.runs.bind("<Double-1>", self._open_run)
        panes.add(runs, weight=1)
        self.reload_settings()
        self.refresh_runs()

    def say(self, text: str, color: str = NOTE_COLOR) -> None:
        self.msg.configure(text=text, foreground=color)

    def reload_settings(self) -> None:
        try:
            self.settings.load()
        except (OSError, ValueError) as exc:    # unreadable TOML: say so, keep the window usable
            self.say(f"search.toml can't be read: {exc}", ERROR_COLOR)
            return
        self.say("Edit any value; it is saved with Save settings, Run search or Re-evaluate.")

    def save(self) -> bool:
        try:
            n = self.settings.save()
        except (OSError, ValueError) as exc:
            self.say(str(exc), ERROR_COLOR)
            return False
        self.say(f"Saved ({n} change{'' if n == 1 else 's'}).", OK_COLOR)
        return True

    def refresh_runs(self, select: str | None = None) -> None:
        self.runs.delete(*self.runs.get_children())
        for folder in deals.list_runs():
            if folder.name not in self.infos:
                self.infos[folder.name] = run_info(folder)
            self.runs.insert("", "end", iid=folder.name, values=self.infos[folder.name])
        if select and self.runs.exists(select):
            self.runs.selection_set(select)
            self.runs.see(select)

    def open_results(self, folder: Path) -> ResultsWindow | None:
        try:
            return ResultsWindow(self, folder)
        except (OSError, ValueError, KeyError) as exc:
            self.say(f"{folder.name} can't be opened: {type(exc).__name__}: {exc}", ERROR_COLOR)
            return None

    def _open_run(self, event) -> None:
        name = self.runs.identify_row(event.y)
        if name:
            self.open_results(deals.RUNS_DIR / name)

    def run_search(self) -> None:
        if not self.save():
            return
        cfg = config.load()
        self._start("Search", lambda progress: deals.run(on_progress=progress),
                    max_requests=cfg.max_requests, expected_requests=last_search_requests())

    def reevaluate(self) -> None:
        runs = self.runs.selection() or self.runs.get_children()
        if not runs:
            self.say("No saved run yet: run a search first.", ERROR_COLOR)
            return
        if not self.save():
            return
        folder = deals.RUNS_DIR / runs[0]       # read on the UI thread, not in the worker
        self._start(f"Re-evaluating {folder.name}", lambda progress: deals.review(folder, on_progress=progress))

    def _start(self, title: str, work, **kwargs) -> RunWindow:
        self.run_btn.configure(state="disabled")
        self.review_btn.configure(state="disabled")
        self.job = RunWindow(self, title, work, self._done, **kwargs)
        return self.job

    def _done(self, summary: dict | None) -> None:
        self.run_btn.configure(state="normal")
        self.review_btn.configure(state="normal")
        if summary:
            self.refresh_runs(select=summary["folder"].name)
            self.results = self.open_results(summary["folder"])


def main() -> None:
    logging.getLogger("deals").setLevel(logging.INFO)
    for name in NOISY_LOGGERS:
        logging.getLogger(name).setLevel(logging.WARNING)
    App().mainloop()


if __name__ == "__main__":
    main()
