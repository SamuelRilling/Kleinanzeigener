"""The results table of a saved run (double-click opens the listing) with the full card of
the selected row, and the read-only text box with clickable links the results window uses."""
import re
import tkinter as tk
import webbrowser
from tkinter import ttk

import report

URL_RE = re.compile(r"(https?://[^\s)\]>|]+)")   # stops at a Markdown link's ")"
SECTIONS = ("Underpriced", "Featured", "Passing, not featured", "Bundles", "Special cases", "Closest misses",
            "Filtered")
MISSES_SHOWN = 15
COLUMNS = (("section", "Section", 140), ("ask", "List €", 55), ("eff", "Eff. €", 55), ("worst", "Worst €", 60),
           ("fair", "Fair €", 55), ("delta", "Δ", 45), ("tier", "Tier", 40), ("title", "Listing", 300),
           ("where", "Where", 210), ("flags", "Flags", 260))


def group(records: list[dict]) -> list[tuple[str, dict]]:
    """(section, record) in report order."""
    passed = [r for r in records if not r["reject"]]
    misses = sorted((r for r in records if r["reject"] in ("over_budget", "am4_over_550")),
                    key=lambda r: r.get("budget", r["effective"]))
    under = sorted((r for r in passed + misses if r.get("value") == "under"), key=lambda r: r["fair_delta"])
    return ([("Underpriced", r) for r in under]
            + [("Featured", r) for r in passed if r["track"] == "pc" and r.get("featured")]
            + [("Passing, not featured", r) for r in passed if r["track"] == "pc" and not r.get("featured")]
            + [("Bundles", r) for r in passed if r["track"] == "bundle"]
            + [("Special cases", r) for r in records if r["special"]]
            + [("Closest misses", r) for r in misses[:MISSES_SHOWN]]
            + [("Filtered", r) for r in records if r["reject"] in report.MISPRICE_REJECTS])


def details(r: dict) -> str:
    """The verification card for a passing listing, a short verdict + text for the rest."""
    if r["tier"] is not None and not r["reject"]:
        return report.card(1, r).replace("### 1. ", "", 1)
    c = report.build_cells(r)
    text = " · ".join(" ".join(p.split()) for p in report.CLAUSE_SPLIT_RE.split(r["description"]) if p.strip())
    why = r["reject"] + (f" (GPU + RAM alone worth ≥ {r['parts_floor']} €)" if r["reject"] == "price_below_parts_value" else "")
    return (f"{r['title']}\n{r['url']} · {report.ask_txt(r)} · {report.where(r)}\n- Rejected: {why}"
            f"{' (a special case: worth it with a GPU bought)' if r['special'] else ''}\n- CPU {c['cpu']} · RAM {c['ram']} "
            f"· GPU {c['gpu']} · PSU {c['psu']} · SSD {c['ssd']}\n- Fixes {report.fixes_txt(r)} → effective "
            f"{report.eff_txt(r)} € · flags: {', '.join(r['flags'] + r['scam']) or '—'}\n\n> {text}")


class LinkText(ttk.Frame):
    """Scrollable read-only text; URLs are clickable."""

    def __init__(self, master, font=("Segoe UI", 9), height: int = 10) -> None:
        super().__init__(master)
        self.text = tk.Text(self, wrap="word", font=font, height=height, state="disabled")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_config("link", foreground="#0b57d0", underline=True)
        self.text.tag_bind("link", "<Button-1>", self._click_link)
        self.text.tag_bind("link", "<Enter>", lambda _: self.text.configure(cursor="hand2"))
        self.text.tag_bind("link", "<Leave>", lambda _: self.text.configure(cursor=""))

    def set(self, body: str) -> None:
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        for part in URL_RE.split(body):
            self.text.insert("end", part, ("link",) if URL_RE.fullmatch(part) else ())
        self.text.configure(state="disabled")

    def _click_link(self, event) -> None:
        start = self.text.index(f"@{event.x},{event.y}")
        ranges = self.text.tag_prevrange("link", start + "+1c")
        if ranges:
            webbrowser.open(self.text.get(*ranges).strip())


class ResultsTab(ttk.Frame):
    def __init__(self, master, records: list[dict], basis: str) -> None:
        super().__init__(master, padding=10)
        grouped = group(records)
        counts = " · ".join(f"{s}: {sum(1 for g, _ in grouped if g == s)}" for s in SECTIONS)
        ttk.Label(self, wraplength=1050, justify="left",
                  text=f"{counts}\nBudget judged on the {basis} price. Worst € adds the fixes the listing leaves open. "
                       "Double-click a row to open the listing; links below are clickable.").pack(anchor="w", pady=(0, 4))
        panes = ttk.PanedWindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)
        table = ttk.Frame(panes)
        self.tree = ttk.Treeview(table, columns=[c for c, *_ in COLUMNS], show="headings", height=12)
        for col, title, width in COLUMNS:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, stretch=col in ("title", "flags"))
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda _: self._select())
        self.tree.bind("<Double-1>", lambda _: self._open_listing())
        colors = ("#c8e6c9", "#e8f5e9", "#fffde7", "#e3f2fd", "#f3e5f5", "#fff3e0", "#fbe9e7")
        for section, color in zip(SECTIONS, colors):
            self.tree.tag_configure(section, background=color)
        panes.add(table, weight=3)
        self.card = LinkText(panes)
        panes.add(self.card, weight=2)
        self.rows = {}
        for i, (section, r) in enumerate(grouped):
            iid = str(i)
            tier = "" if r["tier"] is None else r["tier"]
            self.tree.insert("", "end", iid=iid, tags=(section,), values=(
                section, f"{r['ask']:g}", r["effective"], r.get("worst", r["effective"]), r.get("fair") or "",
                report.delta_txt(r), tier, r["title"][:90],
                report.where(r),
                ", ".join(r["flags"] + ([r["reject"]] if r["reject"] else []))))
            self.rows[iid] = r
        self.card.set("Select a row to see its card and full listing text." if grouped else
                      "Nothing to show in this run.")

    def _select(self) -> None:
        sel = self.tree.selection()
        if sel:
            self.card.set(details(self.rows[sel[0]]))

    def _open_listing(self) -> None:
        sel = self.tree.selection()
        if sel and self.rows[sel[0]].get("url"):
            webbrowser.open(self.rows[sel[0]]["url"])
