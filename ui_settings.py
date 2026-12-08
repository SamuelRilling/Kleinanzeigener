"""The settings table: every search.toml setting as one editable row (section, setting,
value, the file's own comment as help). Saved through config.save, so comments stay."""
import tkinter as tk
from tkinter import ttk

import config
from policy import PICKUP_CHOICES, PRICE_BASES

CHOICES = {
    "budget.price_basis": PRICE_BASES, "rules.pickup_only": PICKUP_CHOICES,
    "rules.am4_min_ram_gb": (16, 32, 48, 64), "rules.min_vram_gb": (4, 6, 8, 10, 11, 12, 16, 20, 24),
    "search.sort": tuple(sorted(config.SORTS)),
}
VALUE_WIDTH = 34          # characters
HELP_WRAP = 520           # pixels
WHEEL_STEP = 120


def help_texts(text: str) -> dict:
    """{"section" or "section.key": its comment} from TOML text. A comment belongs to the
    setting on its line, to the indented lines under it, or (unindented) to the next one."""
    out, section, last, above, depth = {}, "", None, [], 0
    for line in text.splitlines():
        value, comment = config._split_comment(line)
        comment, value = comment.strip().lstrip("#").strip(), value.strip()
        head = config.SECTION_RE.match(line)
        if depth:                                   # inside a multi-line list
            depth += value.count("[") - value.count("]")
        elif head:
            section = last = head.group(1)
        elif value:
            last = f"{section}.{value.split('=', 1)[0].strip()}"
            depth = value.count("[") - value.count("]")
            out[last], above = " ".join(above), []
        elif not comment:
            last, above = None, []
            continue
        elif not (line[0].isspace() and last):
            above.append(comment)
            last = None
            continue
        if comment and last:
            out[last] = f"{out.get(last, '')} {comment}".strip()
    return out


def parse_list(text: str) -> list[str]:
    """Comma- or line-separated words -> list, blanks dropped."""
    return [t.strip() for t in text.replace("\n", ",").split(",") if t.strip()]


def typed(raw, old, key: str):
    """What the row holds, as the type the file has; ValueError names the setting."""
    if isinstance(old, bool):
        return bool(raw)
    if isinstance(old, list):
        return parse_list(raw)
    if isinstance(old, str):
        return raw.strip()
    try:
        return int(raw.strip()) if isinstance(old, int) else float(raw.strip().replace(",", "."))
    except ValueError:
        raise ValueError(f"{key}: not a valid {type(old).__name__}") from None


class SettingsTable(ttk.Frame):
    def __init__(self, master, path=None) -> None:
        super().__init__(master)
        self.path = path or config.DEFAULT_FILE
        self.data, self.widgets = {}, {}          # key -> BooleanVar | StringVar | tk.Text
        self.canvas = tk.Canvas(self, highlightthickness=0, height=470)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas)
        self.canvas.create_window(0, 0, window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._wheel(self.canvas)

    def load(self) -> None:
        """Fill the table from the file; unsaved edits are dropped."""
        self.data = config.raw(self.path)
        helps = help_texts(self.path.read_text(encoding="utf-8"))
        for child in self.body.winfo_children():
            child.destroy()
        self.widgets = {}
        for col, title in enumerate(("Section / setting", "Value", "What it does")):
            self._cell(ttk.Label(self.body, text=title, font=("Segoe UI", 9, "bold")), 0, col)
        row = 1
        for section, values in self.data.items():
            head = ttk.Label(self.body, text=f"[{section}]  {helps.get(section, '')}", font=("Segoe UI", 10, "bold"),
                             foreground="#0b3d91", wraplength=HELP_WRAP + 400, justify="left")
            self._wheel(head)
            head.grid(row=row, column=0, columnspan=3, sticky="w", padx=4, pady=(12, 2))
            row += 1
            for name, value in values.items():
                key = f"{section}.{name}"
                self._cell(ttk.Label(self.body, text=name), row, 0, padx=(18, 4))
                self._cell(self._editor(key, value), row, 1)
                self._cell(ttk.Label(self.body, text=helps.get(key, ""), foreground="#555",
                                     wraplength=HELP_WRAP, justify="left"), row, 2)
                row += 1

    def _cell(self, widget, row: int, col: int, padx=4) -> None:
        self._wheel(widget)
        widget.grid(row=row, column=col, sticky="nw", padx=padx, pady=2)

    def _editor(self, key: str, value):
        if isinstance(value, list):
            text = tk.Text(self.body, width=VALUE_WIDTH + 8, wrap="word", font=("Segoe UI", 9))
            joined = ", ".join(value)
            text.configure(height=min(10, len(joined) // (VALUE_WIDTH + 8) + 2))
            text.insert("1.0", joined)
            self.widgets[key] = text
            return text
        if isinstance(value, bool):
            var = tk.BooleanVar(self, value)
            widget = ttk.Checkbutton(self.body, variable=var)
        elif key in CHOICES:
            var = tk.StringVar(self, str(value))
            widget = ttk.Combobox(self.body, textvariable=var, state="readonly", width=VALUE_WIDTH - 3,
                                  values=[str(c) for c in CHOICES[key]])
        else:
            var = tk.StringVar(self, str(value))
            widget = ttk.Entry(self.body, textvariable=var, width=VALUE_WIDTH)
        self.widgets[key] = var
        return widget

    def _wheel(self, widget) -> None:
        """The wheel scrolls the table everywhere, also over a dropdown (which it would change)."""
        def scroll(event) -> str:
            if self.body.winfo_reqheight() > self.canvas.winfo_height():
                self.canvas.yview_scroll(-event.delta // WHEEL_STEP * 3, "units")
            return "break"
        widget.bind("<MouseWheel>", scroll)

    def changes(self) -> dict:
        """{section.key: new value} for the rows that differ from the file."""
        out = {}
        for key, widget in self.widgets.items():
            section, name = key.split(".")
            old = self.data[section][name]
            raw = widget.get("1.0", "end") if isinstance(widget, tk.Text) else widget.get()
            value = typed(raw, old, key)
            if value != old:
                out[key] = value
        return out

    def save(self) -> int:
        """Validate and write the edits; returns how many. ValueError leaves the file as it was."""
        edits = self.changes()
        if edits:
            config.save(edits, self.path)
        config.load(self.path)        # also validates an unchanged file
        self.load()
        return len(edits)
