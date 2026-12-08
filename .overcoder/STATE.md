# STATE — Kleinanzeigener
Seat: #2
Goal: a Kleinanzeigen.de used-PC search tool that finds the best AI/workstation PC per Target.md (the build, not the search itself)
Now:
- App: desktop shortcut (D:\Escritorio\Kleinanzeigener.lnk) → main window (every setting in one table, saved runs list) → output window (progress bars, ETA) → results window (List, Table, Raw text, Prompts, Rules tabs) (6c96b07)
- Search + full-text fetch + offline re-evaluation of saved runs (deals.py)
- Rules: Brief as code; Intel judged case by case; confirmed vs unconfirmed fixes; list / effective / worst price; pickup-only filter
- Fair prices: prices.toml (hand-calibrated by prompts/price_calibration.md, with sanity check) → under/overpriced flags, B0 section; prices.toml calibrated on 2026-12-08_105632 (holdout 10.9 %); ⚠ now on 563 of 1,475 PC rows, 5 of 11 passing (58a26c7)
- AI passes: ai_prompt.md (pick), offer_prompt.md (best offer), performance_prompt.md (best performance) per run folder, copy buttons in Results
- Parser fixed for the judging pass's misreads (31dd143); 186 offline tests pass
- Latest data: runs/2026-12-08_105632 (live, 2,337 listings) and its re-evaluation runs/2026-12-08_113855_review (8 passing, pick = AM4 "Black Friday" 48 GB)
Runs in flight: none
Next: none planned
Decisions:
- 2026-12-08 · app: every search.toml setting editable, judge stays the AI-PC Brief; desktop shortcut, no .exe; saved runs listed · user
- 2026-11-23 · PSU counts as a confirmed fix under 650 W (850 W for 24 GB cards) · user
- 2026-11-23 · Intel PC priced with an AM5 swap and compared with the best AM5 deal; strong Intel CPU with no drawback ranks level with AM5 · user
- 2026-11-23 · prices calculated by hand by an agent into a fixed prices.toml shape; flag only, underpriced matters most · user
- 2026-12-08 · tool-v3 merged into main; main is the base, tool-v3 kept equal · user
Open:
- WORK_REPORT.md still describes the old four-tab UI · docs out of date
- Backlog (user, do not build yet): an agent pass that learns from results: market statistics, what to lean into, advice
- Target.md model facts outdated (Strata v0.2.29, IQ2_XS ~42 GB, 3060+DDR4 ≈30 tok/s measured) · user's call whether to update the Brief
- max_details = 2000 left 337 listings unread in the last live run · raise it or accept
- "Priming Brief.md" untracked · commit or keep local
- Parse gaps: AIO/Wasserkühlung not a cooler (judge correction 3277513242); SSD_CAP_RE may miss "Samsung 870 EVO 1TB" (unchecked) · one small run, not a priority
- main 6c96b07 local only (prices, app, merges); tool-v3 + origin at 7a698d8 · fast-forward + push on the user's word
