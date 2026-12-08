"""Misreads found by the AI judging pass on run 2026-12-08 (texts shortened from the real listings)."""
import parse
import rules


def assess(title: str, desc: str, ask: int = 600, **ad) -> dict:
    return rules.assess({"title": title, "description": desc, "price_amount": ask, "image_count": 3, **ad},
                        rules.DEFAULT_POLICY)


def test_labelled_low_end_gpu_beats_a_suggested_one():
    desc = ("- Prozessor: AMD Ryzen 7 5800X\n- Grafikkarte: NVIDIA GeForce GT 1030 (2 GB)\n- Arbeitsspeicher: 32 GB DDR4\n"
            "- Mit einer stärkeren Grafikkarte, beispielsweise einer RTX 3060 oder RTX 4060, lässt sich daraus "
            "ein ordentlicher Gaming-PC machen.")
    gpu = parse.parse_gpu("Gaming-PC Ryzen 7 5800X | 32 GB RAM", desc)
    assert gpu["name"] == "GT 1030" and gpu["vram"] == 2 and not gpu["conflict"]
    assert assess("Gaming-PC Ryzen 7 5800X | 32 GB RAM", desc)["reject"] == "vram_under_12gb"


def test_vram_named_after_model_words():
    gpu = parse.parse_gpu("Gaming PC", "* ZOTAC GeForce RTX 3060 Twin Edge OC 8GB\n* G.Skill 16GB")
    assert gpu["vram"] == 8 and gpu["vram_stated"]
    assert parse.parse_gpu("PC", "RTX 3060 und 16 GB RAM")["vram"] == 12          # RAM figure is not VRAM


def test_vb_written_in_the_text():
    r = assess("PC", "Ryzen 5 7600, RTX 4070, 32GB DDR5\nPreis: 600 € VB")
    assert r["vb"] and r["price"] == 540
    assert not assess("PC", "Ryzen 5 7600, RTX 4070, 32GB DDR5\n600 € Festpreis")["vb"]


def test_parts_set_with_gpu_is_priced_as_parts():
    title = "Intel Core i7  + Rtx 3060+ Ram + Motherboard + Cooler Bundle"
    desc = ("- Prozessor: Intel Core i7-11700F\n- Mainboard: H510M, Sockel LGA1200\n- Arbeitsspeicher: 32 GB DDR4 RAM\n"
            "- CPU-Kühler: inklusive\n- Nvidia RTX 3060 12 GB\n- Komplettes Bundle (CPU, Mainboard, RAM , Gpu und Kühler): 600 € VB")
    r = assess(title, desc)
    assert {"psu", "ssd", "case"} <= set(r["fixes"]) and "parts_set" in r["flags"]
    assert r["build"]["two_slots"]                                                # H510M: 2 DIMM slots
    assert r["effective"] == 540 + 95 + 90 + 65 and r["reject"] == "over_budget"


def test_a_pc_named_bundle_is_not_a_parts_set():
    r = assess("Gaming PC Bundle mit Monitor", "Ryzen 5 7600, RTX 4070, 32GB DDR5, 1TB NVMe")
    assert "parts_set" not in r["flags"] and "case" not in r["fixes"]


def test_storage_sold_extra_is_missing():
    st = parse.parse_storage("PC", "- Netzteil: be quiet 600W\n- Speicher würde extra kosten (100€)")
    assert st["missing"]


def test_no_ram_in_a_bundle():
    r = assess("PC-Upgrade-Bundle, CPU Ryzen9 7900x+ Mainboard b650m",
               "Mainboard: ASRock b650m PG Riptide\nCPU: AMD Ryzen 9 7900x\nOhne Arbeitsspeicher oder Gehäuse", ask=450)
    assert r["build"]["ram_gb"] == {"v": 0, "src": "stated"} and r["path"]["to32"] > 0


def test_sata_models_are_not_nvme():
    st = parse.parse_storage("PC", "- Speicher: 1 TB gesamt (Samsung 860 EVO 500 GB + Samsung 850 EVO 500 GB)")
    assert st["sata"] and not st["nvme"]
    r = assess("PC", "Ryzen 5 7600, RTX 4070, 32GB DDR5\nSSD: Samsung 870 EVO 1TB\nNetzteil: be quiet Pure Power 750W")
    assert r["fixes"].get("ssd") == 90


def test_free_m2_slot_is_not_an_nvme_drive():
    st = parse.parse_storage("PC", "- Speicher: 1 TB (Samsung 860 EVO 500 GB + 850 EVO 500 GB)\n"
                                   "Zwei RAM-Steckplätze und beide M.2-Slots sind frei")
    assert st["sata"] and not st["nvme"]
    assert parse.parse_storage("PC", "Samsung 980 Pro M.2 2TB")["nvme"]
