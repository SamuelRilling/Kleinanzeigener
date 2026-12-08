"""Output window of one job (a search or a re-evaluation): progress bars, counts, time and
the log. The job runs off the UI thread; everything it reports comes through one queue."""
import logging
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk

POLL_MS = 100


class QueueHandler(logging.Handler):
    def __init__(self, q: queue.Queue):
        super().__init__()
        self.q = q

    def emit(self, record: logging.LogRecord) -> None:
        self.q.put(("warn" if record.levelno >= logging.WARNING else "log", self.format(record)))


def clock(seconds: float) -> str:
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"


def time_left(done: int, total: int, elapsed: float) -> str:
    """Linear estimate for the current step: the pace so far times what is left."""
    if not done or total <= 0 or elapsed <= 0:
        return "—"
    return clock(elapsed / done * max(0, total - done))


class RunWindow(tk.Toplevel):
    def __init__(self, master, title: str, work, on_done, max_requests: int = 0,
                 expected_requests: int = 0) -> None:
        """`work(on_progress)` returns the run summary; `on_done(summary or None)` follows.
        max_requests > 0 means a search, else a re-evaluation."""
        super().__init__(master)
        self.title(title)
        self.geometry("760x560")
        self.on_done, self.searching = on_done, max_requests > 0
        self.max_requests = max_requests
        self.expected = min(expected_requests or max_requests, max_requests)
        self.q: queue.Queue = queue.Queue()
        self.errors, self.counts, self.running = 0, {}, True
        self.started = self.step_started = time.monotonic()
        self.step = ""
        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        top.columnconfigure(1, weight=1)
        self.bars = {}
        rows = (("requests", "Search requests"), ("details", "Full listings read")) if self.searching else (
            ("judged", "Listings judged"),)
        for row, (key, label) in enumerate(rows):
            ttk.Label(top, text=label).grid(row=row, column=0, sticky="w", pady=3)
            bar = ttk.Progressbar(top, maximum=1)
            bar.grid(row=row, column=1, sticky="ew", padx=8)
            text = ttk.Label(top, text="0", width=18)
            text.grid(row=row, column=2, sticky="w")
            self.bars[key] = (bar, text)
        self.times = ttk.Label(top, font=("Segoe UI", 10))
        self.times.grid(row=len(rows), column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.found = ttk.Label(top, font=("Segoe UI", 12, "bold"))
        self.found.grid(row=len(rows) + 1, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.status = ttk.Label(top, foreground="#555", text="Running. The site is queried politely, so this "
                                "takes a while." if self.searching else "Running. No searches, no API calls.")
        self.status.grid(row=len(rows) + 2, column=0, columnspan=3, sticky="w")
        self.log = tk.Text(self, wrap="word", font=("Consolas", 9), state="disabled")
        self.log.tag_config("warn", foreground="#b00020")
        self.log.tag_config("summary", font=("Consolas", 10, "bold"))
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y", pady=(0, 10))
        self.log.pack(fill="both", expand=True, padx=(10, 0), pady=(0, 10))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._show("Starting search…" if self.searching else "Re-evaluating…")
        threading.Thread(target=self._job, args=(work,), daemon=True).start()
        self._poll()

    def _job(self, work) -> None:
        handler = QueueHandler(self.q)
        handler.setFormatter(logging.Formatter("%(message)s"))
        log = logging.getLogger("deals")
        log.addHandler(handler)
        try:
            self.q.put(("done", work(lambda counts: self.q.put(("progress", counts)))))
        except Exception as exc:  # shown in the window instead of a silent dead thread
            self.q.put(("error", f"{type(exc).__name__}: {exc}"))
        finally:
            log.removeHandler(handler)

    def close(self) -> None:
        if self.running:
            self.status.configure(text="Still running: the window stays until the job ends.", foreground="#b00020")
            self.bell()
        else:
            self.destroy()

    def _show(self, text: str, tag: str = "") -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n", tag or ())
        self.log.see("end")
        self.log.configure(state="disabled")

    def _bar(self, key: str, done: int, total: int, note: str = "") -> None:
        bar, text = self.bars[key]
        bar.configure(maximum=max(total, 1), value=done)
        text.configure(text=f"{done} / {total}{note}")

    def _refresh(self) -> None:
        c, now = self.counts, time.monotonic()
        done, total, step = 0, 0, self.step
        if self.searching:
            reading = c.get("details_total", 0) > 0
            requests = c.get("requests", 0)
            self._bar("requests", requests, requests if reading else self.max_requests, " done" if reading else "")
            self._bar("details", c.get("details_done", 0), c.get("details_total", 0))
            step = "reading" if reading else "searching"
            done, total = ((c["details_done"], c["details_total"]) if reading else (requests, self.expected))
            if c.get("details_done") and c["details_done"] == c["details_total"]:
                self.status.configure(text="All full listings read: judging and writing the run folder…")
        else:
            done, total, step = c.get("judged", 0) // 2, c.get("judged_total", 0) // 2, "judging"
            self._bar("judged", done, total)
        if step != self.step:
            self.step, self.step_started = step, now
        left = time_left(done, total, now - self.step_started) if self.running else "—"
        self.times.configure(text=f"Elapsed {clock(now - self.started)}   ·   about {left} left in this step"
                                  f"   ·   errors: {self.errors}")
        self.found.configure(text=f"Listings {'found' if self.searching else 'loaded'}: {c.get('found', 0)}")

    def _poll(self) -> None:
        while self.running and not self.q.empty():
            kind, payload = self.q.get()
            if kind == "progress":
                self.counts = payload
            elif kind in ("log", "warn"):
                self.errors += kind == "warn"
                self._show(payload, "warn" if kind == "warn" else "")
            else:
                self._finish(payload if kind == "done" else None, payload if kind == "error" else "")
                return
        self._refresh()
        self.after(POLL_MS, self._poll)

    def _finish(self, summary: dict | None, error: str) -> None:
        self.running = False
        if error:
            self.errors += 1
            self._show(error, "warn")
            self.status.configure(text="Failed. See the message below.", foreground="#b00020")
        else:
            self._show("\n" + summary["text"], "summary")
            self.status.configure(text=f"Done. Results in {summary['folder'].name}.", foreground="#1b5e20")
        self._refresh()
        self.on_done(summary)
