"""Results window of one saved run: List (results.md), Table, Raw text, Prompts, Rules."""
import json
import os
import tkinter as tk
from pathlib import Path
from tkinter import ttk

import config
from ui_results import LinkText, ResultsTab
from ui_rules import RulesTab

PRICE_PROMPT = config.ROOT / "prompts" / "price_calibration.md"
PROMPT_FILES = (("AI prompt", "ai_prompt.md"), ("Offer prompt", "offer_prompt.md"),
                ("Performance prompt", "performance_prompt.md"))
MONO = ("Consolas", 9)


def read_run(folder: Path) -> tuple[dict, list[dict]]:
    """(run.json, listings.jsonl rows) of a saved run."""
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    with (folder / "listings.jsonl").open(encoding="utf-8") as f:
        return run, [json.loads(line) for line in f if line.strip()]


def price_prompt(folder: Path) -> str:
    """The calibration prompt, pointed at this run's components.csv and the current table."""
    table = config.ROOT / "prices.toml"
    current = table.read_text(encoding="utf-8") if table.exists() else "(none yet: start from the template)"
    return (PRICE_PROMPT.read_text(encoding="utf-8") + f"\n\n---\n\nDataset: {folder / 'components.csv'}\n"
            f"Full listings: {folder / 'listings.jsonl'}\nWrite the result to: {table}\n\n"
            f"Current prices.toml:\n```toml\n{current}\n```\n")


def prompts(folder: Path) -> list[tuple[str, str | None]]:
    """(name, full text or None when the run predates that prompt)."""
    out = [(name, (folder / file).read_text(encoding="utf-8") if (folder / file).exists() else None)
           for name, file in PROMPT_FILES]
    return out + [("Price calibration prompt", price_prompt(folder))]


class ResultsWindow(tk.Toplevel):
    def __init__(self, master, folder: Path) -> None:
        super().__init__(master)
        run, records = read_run(folder)           # before building: a broken run raises here
        stats = run.get("stats", {})
        source = f"re-evaluation of {stats['review_of']}" if stats.get("review_of") else "search"
        self.title(f"Results — {folder.name}")
        self.geometry("1150x740")
        bar = ttk.Frame(self, padding=(8, 8, 8, 0))
        bar.pack(fill="x")
        ttk.Label(bar, font=("Segoe UI", 10, "bold"),
                  text=f"{folder.name} ({source}): {stats.get('unique', len(records))} listings"
                       f"{' · INCOMPLETE RUN' if stats.get('incomplete') else ''}").pack(side="left")
        ttk.Button(bar, text="Open folder", command=lambda: os.startfile(folder)).pack(side="right")
        ttk.Button(bar, text="Open results.md", command=lambda: os.startfile(folder / "results.md")).pack(
            side="right", padx=6)
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=8)

        listing = LinkText(self.tabs, font=MONO)
        results = folder / "results.md"
        listing.set(results.read_text(encoding="utf-8") if results.exists() else "results.md is not in this run.")
        self.tabs.add(listing, text="List")
        basis = run.get("settings", {}).get("policy", {}).get("price_basis", "effective")
        self.tabs.add(ResultsTab(self.tabs, records, basis), text="Table")
        self.tabs.add(self._raw_tab(records), text="Raw text")
        self.tabs.add(self._prompt_tab(folder), text="Prompts")
        self.tabs.add(RulesTab(self.tabs, run.get("settings", {}).get("policy", {}), stats.get("rejects", {})),
                      text="Rules")

    def _raw_tab(self, records: list[dict]) -> ttk.Frame:
        """Every listing's full text, picked from a list."""
        panes = ttk.PanedWindow(self.tabs, orient="horizontal")
        left = ttk.Frame(panes)
        self.listing_box = tk.Listbox(left, width=60, exportselection=False, font=("Segoe UI", 9))
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.listing_box.yview)
        self.listing_box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.listing_box.pack(side="left", fill="both", expand=True)
        self.listing_box.insert("end", *(f"{r['ask']:g} € · {r['title']}" for r in records))
        self.raw_text = LinkText(panes)
        panes.add(left, weight=1)
        panes.add(self.raw_text, weight=2)

        def show(_=None) -> None:
            picked = self.listing_box.curselection()
            if picked:
                r = records[picked[0]]
                self.raw_text.set(f"{r['title']}\n{r['url']}\n{r['ask']:g} € · {r.get('location') or ''} · "
                                  f"{r['reject'] or 'passes'}"
                                  f"{'' if r.get('full_text') else ' · search preview only'}\n\n{r['description']}")

        self.listing_box.bind("<<ListboxSelect>>", show)
        if records:
            self.listing_box.selection_set(0)
            show()
        return panes

    def _prompt_tab(self, folder: Path) -> ttk.Notebook:
        book = ttk.Notebook(self.tabs)
        for name, text in prompts(folder):
            page = ttk.Frame(book, padding=6)
            row = ttk.Frame(page)
            row.pack(fill="x", pady=(0, 4))
            note = ttk.Label(row, foreground="#555")
            button = ttk.Button(row, text="Copy", command=lambda t=text, n=note, label=name: self._copy(t, n, label))
            button.pack(side="left")
            note.pack(side="left", padx=8)
            body = LinkText(page, font=MONO)
            body.pack(fill="both", expand=True)
            if text is None:
                button.configure(state="disabled")
            body.set(text if text is not None else "Not in this run (an older run): re-evaluate it to add it.")
            book.add(page, text=name)
        return book

    def _copy(self, text: str, note: ttk.Label, name: str) -> None:
        self.clipboard_clear()
        self.clipboard_append(text)
        note.configure(text=f"{name} copied to the clipboard.")
