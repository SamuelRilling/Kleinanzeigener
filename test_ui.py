"""The window's table <-> search.toml round trip, on a copy of the file. Offline."""
import shutil
import tkinter as tk

import pytest

import config
import ui_settings


@pytest.fixture
def table(tmp_path):
    path = tmp_path / "search.toml"
    shutil.copy(config.DEFAULT_FILE, path)
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("no display")
    root.withdraw()
    widget = ui_settings.SettingsTable(root, path)
    widget.load()
    yield widget
    root.destroy()


def test_every_setting_has_a_row_and_unchanged_rows_change_nothing(table):
    assert set(table.widgets) == {f"{s}.{k}" for s, values in config.raw(table.path).items() for k in values}
    assert table.changes() == {}


def test_help_texts_come_from_the_files_comments():
    helps = ui_settings.help_texts(config.DEFAULT_FILE.read_text(encoding="utf-8"))
    assert helps["location.local_radius_km"].startswith("listings within this radius")
    assert '"list"' in helps["budget.price_basis"]                       # the indented continuation
    assert helps["search.terms"].startswith("Matched against title")     # the lines above
    assert helps["budget"].startswith("effective price")


def test_edits_round_trip_with_comments_kept(table):
    before = ui_settings.help_texts(table.path.read_text(encoding="utf-8"))
    table.widgets["budget.limit_eur"].set("720")
    table.widgets["rules.pickup_only"].set("drop")
    table.widgets["bundles.enabled"].set(False)
    for key, words in (("search.terms", "3060, 4070\n AM5"), ("ai.attach", "Target.md, README.md")):
        table.widgets[key].delete("1.0", "end")
        table.widgets[key].insert("1.0", words)
    assert table.save() == 5
    data = config.raw(table.path)
    assert data["budget"]["limit_eur"] == 720 and data["rules"]["pickup_only"] == "drop"
    assert data["bundles"]["enabled"] is False and data["search"]["terms"] == ["3060", "4070", "AM5"]
    assert ui_settings.help_texts(table.path.read_text(encoding="utf-8")) == before
    table.widgets["ai.attach"].delete("1.0", "end")                       # a multi-line list, edited again
    table.widgets["ai.attach"].insert("1.0", "Target.md")
    table.save()
    assert ui_settings.help_texts(table.path.read_text(encoding="utf-8")) == before


def test_a_bad_value_leaves_the_file_alone(table):
    text = table.path.read_text(encoding="utf-8")
    for value in ("many", "-5"):
        table.widgets["search.max_requests"].set(value)
        with pytest.raises(ValueError, match="max_requests"):
            table.save()
    assert table.path.read_text(encoding="utf-8") == text


def test_progress_reports_requests_and_judged_listings():
    import deals
    seen = []
    progress = deals.Progress(seen.append)
    progress.found([{"id": "1"}], requests=4)
    progress.judge(2, 2)
    assert seen[0]["requests"] == 4 and seen[0]["found"] == 1
    assert seen[-1]["judged"] == seen[-1]["judged_total"] == 2


def test_time_left_follows_the_pace():
    import ui_run
    assert ui_run.time_left(10, 30, 5) == "0:10" and ui_run.time_left(0, 30, 5) == "—"
    assert ui_run.clock(3725) == "1:02:05"
