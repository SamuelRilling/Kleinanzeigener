"""Rules tab of the results window: every selection rule and fix cost with the value this run
used and how many listings the rule dropped. Values are edited in the main window."""
import tkinter as tk
from tkinter import ttk

import config

# (key, label, reject reason it drives; a trailing "_" matches a prefix)
RULES = [
    ("budget.price_basis", "Price the limits are judged on", None),
    ("rules.am4_min_ram_gb", "DDR4 (AM4, DDR4 Intel) minimum RAM, GB (Brief: 64)", "ddr4_under_"),
    ("rules.min_vram_gb", "Minimum GPU VRAM, GB (Brief: 12)", "vram_under_"),
    ("rules.allow_intel", "Judge Intel case by case (off: drop all; 10th gen and older always dropped)", "intel_"),
    ("rules.allow_arc", "Allow Intel Arc GPUs", "intel_arc"),
    ("rules.allow_apu_x4", "Allow Ryzen 8500G / 8300G", "apu_pcie_x4"),
    ("rules.allow_sff", "Allow Mini-ITX / small cases", "itx_or_sff"),
    ("rules.allow_oem", "Allow OEM prebuilts (Dell, HP, Lenovo…)", "oem_prebuilt"),
    ("rules.allow_mini_pc", "Allow mini-PCs / handhelds", "mini_pc_or_handheld"),
    ("rules.pickup_only", "Pickup-only listings (Nur Abholung)", "pickup_"),
    ("rules.misprice_share", "Mispriced below share of GPU + RAM value (0 = off)", "price_below_parts_value"),
    ("rules.scam_signals_drop", "Scam signals that drop a listing", "scam_signals"),
    ("prices.underpriced_pct", "Underpriced: ask this % below fair price (flag)", None),
    ("prices.overpriced_pct", "Overpriced: ask this % above fair price (flag)", None),
]
FIXES = [
    ("fixes.psu_min_w", "Stated PSU below this is a fix (W)"),
    ("fixes.psu_min_24gb_w", "… for a 24 GB card (W)"),
    ("fixes.psu_eur", "PSU fix (€)"), ("fixes.psu_24gb_eur", "PSU fix for 24 GB cards (€)"),
    ("fixes.cooler_eur", "Cooler fix (€)"), ("fixes.ssd_eur", "SSD fix (€)"),
    ("fixes.gpu_eur", "GPU for bundles / special cases (€)"), ("fixes.case_eur", "Case for bundles (€)"),
]
FIELD_OF = {key: field for field, key in config.POLICY_KEYS.items()}


def reject_count(rejects: dict, reason: str | None) -> int:
    if not reason:
        return 0
    return sum(n for r, n in rejects.items() if (r.startswith(reason) if reason.endswith("_") else r == reason))


class RulesTab(ttk.Frame):
    def __init__(self, master, policy: dict, rejects: dict) -> None:
        """`policy` and `rejects` are the run's own, from its run.json."""
        super().__init__(master, padding=10)
        ttk.Label(self, foreground="#555", wraplength=1000, justify="left",
                  text="Values this run was judged with, and how many listings each rule threw out (each listing "
                       "counts under the first rule that hits it). Change them in the main window, then "
                       "Re-evaluate saved run.").pack(anchor="w", pady=(0, 6))
        body = ttk.Frame(self)
        body.pack(fill="x")
        for col, (title, rows) in enumerate((("What gets discarded", RULES), ("Fix costs added to the price", FIXES))):
            box = ttk.LabelFrame(body, text=title, padding=8)
            box.grid(row=0, column=col, sticky="nsew", padx=(0, 6))
            for row, (key, label, *reason) in enumerate(rows):
                n = reject_count(rejects, reason[0]) if reason else 0
                cells = [label, str(policy.get(FIELD_OF[key], "—"))] + ([f"drops {n}" if n else "—"] if reason else [])
                for i, text in enumerate(cells):
                    ttk.Label(box, text=text, foreground="#7a4b00" if i == 2 else "").grid(
                        row=row, column=i, sticky="w", padx=(0, 10), pady=1)
        ttk.Label(self, text="All rejects in this run", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 2))
        box = tk.Text(self, height=6, wrap="word", font=("Consolas", 9))
        box.insert("1.0", "\n".join(f"{n:5}  {r}" for r, n in sorted(rejects.items(), key=lambda x: -x[1]))
                   or "None.")
        box.configure(state="disabled")
        box.pack(fill="both", expand=True)
