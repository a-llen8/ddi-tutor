"""The drug page: one drug and its partners by severity, in Pair lookup."""
import re
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from ml.drug_page import (LEVELS, PARTNER_CAP, build_partner_index, columns_of,
                          drug_page, md_escape, visible)
from ml.lookup_predictions import (load_coverage, load_pairs_app, covered_id_set,
                                   names_app)

APP = str(Path(__file__).resolve().parent.parent / "app.py")
IDS, SEV = load_pairs_app()
INDEX = build_partner_index(SEV)
NAMES = names_app(IDS)
COVERED = covered_id_set(IDS, load_coverage())


def page(name):
    return drug_page(name, IDS, INDEX, COVERED, NAMES)


def open_page(name="", extra=None):
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["main_tabs"] = "Pair lookup"
    at.session_state["lk_mode"] = "Browse one drug"
    if name:
        at.session_state["dp_name"] = name
    for key, value in (extra or {}).items():
        at.session_state[key] = value
    return at.run()


def page_html(at):
    """Everything the page says: markdown, captions, notices, warnings, without the CSS."""
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    parts += [i.value for i in at.info] + [w.value for w in at.warning]
    return re.sub(r"<style>.*?</style>", "", " ".join(parts), flags=re.S)


def test_warfarin_has_864_partners_split_by_severity():
    p = page("warfarin")
    assert p["status"] == "ok" and p["total"] == 864
    assert p["counts"] == {"Major": 133, "Moderate": 370, "Minor": 63, "Unknown": 298}
    assert not p["outside"]


def test_partners_are_sorted_a_to_z_and_never_include_the_drug_itself():
    p = page("warfarin")
    for level in LEVELS:
        names = p["groups"][level]
        assert names == sorted(names, key=lambda n: (n.lower(), n))
        assert "Warfarin" not in names


def test_alias_resolves_and_keeps_its_note():
    p = page("aspirin")
    assert p["status"] == "ok" and p["drug"] == "Acetylsalicylic acid"
    assert "listed in DDInter as" in p["note"]


def test_unknown_name_and_empty_name_need_a_fix():
    assert page("warfarinn")["status"] == "needs_fix"
    assert page("   ")["status"] == "needs_fix"


def test_drug_outside_the_8_files_is_flagged_and_still_lists_its_partners():
    p = page("abacavir")
    assert p["status"] == "ok" and p["outside"]
    assert p["total"] == 93


def test_visible_caps_and_filters():
    names = [f"drug{i:03d}" for i in range(250)]
    shown, matching = visible(names)
    assert len(shown) == PARTNER_CAP and matching == 250
    shown, matching = visible(names, " DRUG24 ")
    assert matching == 10 and shown[0] == "drug240"


def test_columns_keep_runs_in_order():
    cols = columns_of(list("abcdefg"))
    assert cols == [list("abc"), list("def"), list("g")]
    assert columns_of([]) == [[], [], []]


def test_md_escape_blocks_markdown_and_html():
    out = md_escape("a*b_c<d>[e]")
    assert "<" not in out.replace("\\<", "") and "*" not in out.replace("\\*", "")


def test_default_mode_is_still_the_pair_check():
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["main_tabs"] = "Pair lookup"
    at.run()
    assert not at.exception
    assert at.radio(key="lk_mode").value == "Check a pair"
    assert at.text_input(key="lk_a") is not None


def test_app_shows_warfarin_total_and_major_pill():
    at = open_page("warfarin")
    assert not at.exception
    html = page_html(at)
    assert "864 documented partners" in html
    assert "ddi-major" in html
    assert "Showing the first 100 of 133" in html


def test_app_filter_narrows_the_list():
    at = open_page("warfarin", {"dp_filter": "zzzz-no-such-drug"})
    assert not at.exception
    assert "No partner matches the filter" in page_html(at)


def test_app_outside_drug_shows_the_incomplete_note_with_not_safe_wording():
    at = open_page("abacavir")
    html = page_html(at)
    assert "outside the 8 DDInter class files" in html
    assert "does not mean safe" in html


def test_app_unknown_name_shows_a_warning_not_a_crash():
    at = open_page("warfarinn")
    assert not at.exception
    assert any("not found" in w.value for w in at.warning)


def test_drug_page_shows_no_prediction_and_no_percentage():
    at = open_page("warfarin")
    html = page_html(at)
    assert "Predicted" not in html and "%" not in html


def test_drug_box_and_mode_survive_leaving_the_tab():
    at = open_page("warfarin")
    at.session_state["main_tabs"] = "Flashcards"
    at.run()
    at.session_state["main_tabs"] = "Pair lookup"
    at.run()
    assert at.radio(key="lk_mode").value == "Browse one drug"
    assert at.text_input(key="dp_name").value == "warfarin"