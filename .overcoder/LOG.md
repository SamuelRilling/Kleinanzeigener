# LOG
2026-11-23 · Intel/fixes/prices/pickup build · opus (this session, not Overcoder-dispatched) · Intel case by case, confirmed fixes, two prices, pickup filter, UI · ca05b4d..41da395
2026-11-23 · fair-price table · opus (this session) · prices.py, calibration prompt, under/overpriced flags, B0, UI columns · f56663e..30e01c5
2026-12-08 · price sanity check + merge + README · opus (this session) · agent check per key, fair_price_doubtful, tool-v3 → main · 194f6ac, 6959486
2026-12-08 · comparison prompts · opus (this session) · best_offer.md, best_performance.md, evidence rules in ai_pass.md · 968d95f, c34fdd8
2026-12-08 · live test run + judging pass · opus (this session + 1 subagent) · runs/2026-12-08_105632, ai_answer.md · no commit (data in runs/, gitignored)
2026-12-08 · judging-pass parser fixes · opus (this session) · 9 misreads fixed, 180 tests · 31dd143, 7a698d8
2026-12-08 · seat #2 seated · opus · handover from #1 read back and folded into STATE · uncommitted
2026-12-08 · price-calibration · sonnet/medium · prices.toml, factor 1.074, base 86, 829 rows, holdout 0.109; 203/236 keys not ok · 918b578
2026-12-08 · price-checks · sonnet/medium · step-6 rules: discontinued ok at n≥8, age test dropped; clean rows 0→912/1,475, passing 0→6/11 · 58a26c7
2026-12-08 · app-ui · sonnet/medium · shortcut, settings table, saved runs, output window with bars, results window with tabs; 186 tests · 6c96b07
## Tips
- Patch scripts written via bash heredocs lose `\b` (becomes a backspace char): write them with the Write tool or check for chr(8) after.
- The AI judging pass is the best parser test: run it on a fresh live run, then turn its Corrections table into tests.
