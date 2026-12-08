# STATE — Kleinanzeigener
Seat: #1
Goal: a Kleinanzeigen.de used-PC search tool that finds the best AI/workstation PC per Target.md (the build, not the search itself)
Now:
- Search + full-text fetch + offline re-evaluation of saved runs (deals.py); Tkinter launcher with Settings / Selection rules / Run / Results tabs
- Rules: Brief as code; Intel judged case by case; confirmed vs unconfirmed fixes; list / effective / worst price; pickup-only filter
- Fair prices: prices.toml (hand-calibrated by prompts/price_calibration.md, with sanity check) → under/overpriced flags, B0 section; prices.toml not yet created
- AI passes: ai_prompt.md (pick), offer_prompt.md (best offer), performance_prompt.md (best performance) per run folder, copy buttons in Results
- Parser fixed for the judging pass's misreads (31dd143); 180 offline tests pass
- Latest data: runs/2026-12-08_105632 (live, 2,337 listings) and its re-evaluation runs/2026-12-08_113855_review (8 passing, pick = AM4 "Black Friday" 48 GB)
Runs in flight: none
Next: none planned
Decisions:
- 2026-11-23 · PSU counts as a confirmed fix under 650 W (850 W for 24 GB cards) · user
- 2026-11-23 · Intel PC priced with an AM5 swap and compared with the best AM5 deal; strong Intel CPU with no drawback ranks level with AM5 · user
- 2026-11-23 · prices calculated by hand by an agent into a fixed prices.toml shape; flag only, underpriced matters most · user
- 2026-12-08 · tool-v3 merged into main; main is the base, tool-v3 kept equal · user
Open:
- Calibrate prices.toml on runs/2026-12-08_105632 · blocks every fair-price flag and B0
- Target.md model facts outdated (Strata v0.2.29, IQ2_XS ~42 GB, 3060+DDR4 ≈30 tok/s measured) · user's call whether to update the Brief
- max_details = 2000 left 337 listings unread in the last live run · raise it or accept
- "Priming Brief.md" untracked · commit or keep local
