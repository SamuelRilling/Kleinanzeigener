# HANDOVER · 2026-12-08 · local_c78a3dfb-ed79-4467-ba43-60dcc02fcadc
Successor: #2
Plans: none
In flight: none
Next action: ask the user for the next goal; offer price calibration first (Open in STATE). Waits on the user.
Pending: none planned
Waiting on the user:
- Calibrate prices.toml on runs/2026-12-08_105632 (Copy price prompt → an agent fills it)? I'd do it: without it no listing gets a fair price or an underpriced flag. Uses web lookups of new prices, no Kleinanzeigen calls.
- Update Target.md's model facts to what the judging pass found (Strata v0.2.29, IQ2_XS ~42 GB not 46, 3060 + DDR4/PCIe 3.0 ≈ 30 tok/s measured, not ~62)? I'd do it, after the user confirms, since the Brief is theirs.
Cleared by the user: nothing outstanding (all cleared work is committed and pushed, 7a698d8)
Only in my context:
- The user is a mechanical engineer moving into AI-assisted development; wants plain verdicts, concise answers, no filler (global CLAUDE.md).
- Standing preferences saved to memory: no live searches unasked, commit/push only when asked, every rule change also in UI + docs.
- Unfixed misread: "Wasserkühlung" / AIO is not recognised as a cooler (judge's Mannheim correction 3277513242); harmless today (only matters for hot CPUs) but open.
- Suspicion, unchecked: SSD_CAP_RE misses a capacity written after a model name ("SSD: Samsung 870 EVO 1TB" → gb None).
- This session ran at medium effort, not the Overcoder-required high; all work here was done directly, not via dispatched runs.
- Bash on Windows: heredoc patch scripts turned `\b` into backspace chars once, and € gets garbled through stdin; write files with the Write tool.
Don't redo:
- The judging pass on runs/2026-12-08_105632 is done (ai_answer.md in that folder); its 9 corrections are fixed and tested (test_misreads.py) except the AIO cooler.
- The re-evaluated run runs/2026-12-08_113855_review already reflects the fixes; the program now picks the judge's listing.
- tool-v3 → main merge is done; both branches equal at 7a698d8 on origin.

## Map (max 40 lines; tag every claim [ran] [read] or [told] — told = relayed, unchecked)
What it is: Python stdlib tool (Tkinter UI, tomllib) that searches Kleinanzeigen.de for used PCs and judges them by Target.md (the Brief) for a local AI coding agent + gaming; writes a run folder an AI pass reads. [read]
Run/check: `python -m pytest -q` (180 tests, ~1 s, offline) [ran]. `launch.bat` → `pythonw ui.py` [read]. `python deals.py` = live search, ~10 min, API quota, needs the kleinanzeigen-mcp server at the absolute path `MCP_DIR` in deals.py [ran]. Offline re-evaluation: `deals.review(Path("runs/<folder>"))` [ran].
Worktrees: runs/ and prices.toml are gitignored or absent, so a worktree has no saved data; point re-evaluation at the main checkout's runs/ by absolute path. [read]
Files:
- search.toml / config.py / policy.py → settings, validated; every rule knob is a Policy field via config.POLICY_KEYS [read]
- text.py / parse.py → listing text → parts (clauses, labels, negation, hypothetical/not-installed context) [read]
- hardware.py → GPU/CPU/board facts, Intel facts, PCIe link, headroom [read]
- rules.py → the Brief as code: extract, hard_reject, fix_ledger, tiers, assess, finalize, flags [read]
- prices.py → prices.toml load/shape check, fair price, components.csv [read]
- deals.py → search, details, evaluate, reevaluate/review [read]
- report.py → run folder: results.md, ai_prompt / offer_prompt / performance_prompt, listings.jsonl, components.csv [read]
- ui.py, ui_form.py, ui_rules.py, ui_results.py → the four tabs [read]
- prompts/ai_pass.md, best_offer.md, best_performance.md, price_calibration.md → AI pass instructions [read]
- README.md (overview), WORK_REPORT.md (full reference of rules and flags) — read these instead of copying [read]
Main flow: deals.scan → discover (searches) → dedupe → rules.assess on snippets → fetch_details (reuses ≤7-day text) → evaluate → rules.assess with prices table → rules.finalize → report.write_run → runs/<date_time>/ (user data written here and runs/seen.json). [read]
Invariants and traps:
- Unconfirmed fixes go to Worst € only, never the budget price: intended (user ruling). [read]
- AM4 / DDR4 builds pass as tier 5: intended, ranked last. [read]
- Intel is allowed (allow_intel = true) although the Brief rejects it: user ruling, listed in every report's deviations. [read]
- B0 is empty and value flags absent until prices.toml exists: intended. [ran]
- Existing tests compare parse_storage dicts exactly; a new key needs those tests updated. [ran]
- "Priming Brief.md" is untracked on purpose so far (user never asked to commit it). [ran]
Thin: deals.py search/discover internals and the MCP server; ui_form.py; hardware.py PCIe tables (never edited this cycle).
