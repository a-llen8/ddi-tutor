import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.helpers import open_tab

APP = str(Path(__file__).resolve().parent.parent / "app.py")

NOTICE_TEXT = "It never means safe."
NUMBER = re.compile(r"\d\s*%|\bpercent|\bscore|\b0\.\d+", re.IGNORECASE)
BAND_WORDS = ("band", "similarity", "predicted")
PREDICTED_PAIR = ("abacavir", "abaloparatide")
CASE_DRUGS = "warfarin\namiodarone\nabacavir"


def open_app(tab, **state):
    at = AppTest.from_file(APP, default_timeout=120)
    open_tab(at, tab)
    for key, value in state.items():
        at.session_state[key] = value
    return at.run()


def page_text(at):
    parts = []
    for el in at.markdown:
        parts.append(re.sub(r"<style.*?</style>", "", el.value, flags=re.DOTALL))
    for group in (at.caption, at.info, at.warning, at.success):
        parts.extend(el.value for el in group)
    return "\n".join(parts)


def no_number_on_band_lines(at):
    lines = [ln for ln in page_text(at).splitlines()
             if any(w in ln.lower() for w in BAND_WORDS)]
    return not any(NUMBER.search(ln) for ln in lines)


def check_page(at):
    assert not at.exception
    assert NOTICE_TEXT in page_text(at)


def test_interaction_checker_opens():
    check_page(open_app("Interaction checker"))


def test_pair_lookup_check_a_pair_opens():
    check_page(open_app("Pair lookup", lk_mode="Check a pair"))


def test_pair_lookup_browse_one_drug_opens():
    at = open_app("Pair lookup", lk_mode="Browse one drug", dp_name="warfarin")
    check_page(at)
    assert "documented partners" in page_text(at)


def test_pair_lookup_band_is_a_word_not_a_number():
    at = open_app("Pair lookup", lk_mode="Check a pair",
                  lk_a=PREDICTED_PAIR[0], lk_b=PREDICTED_PAIR[1])
    check_page(at)
    text = "\n".join(el.value for el in at.info)
    assert "Predicted, not confirmed" in text
    assert any(band in text for band in ("Low", "Medium", "High"))
    assert no_number_on_band_lines(at)


def test_case_simulator_typed_opens():
    at = open_app("Case simulator", case_mode="Type my own", case_text=CASE_DRUGS)
    check_page(at)
    assert no_number_on_band_lines(at)


def test_case_simulator_random_opens():
    at = open_app("Case simulator", case_mode="Random case")
    check_page(at)
    assert no_number_on_band_lines(at)


@pytest.mark.parametrize("deck", ["Common drugs", "All graded pairs"])
def test_flashcards_open_in_both_decks(deck):
    at = open_app("Flashcards", fc_deck=deck)
    check_page(at)
    assert len(at.session_state["fc_cards"]) == 1


def test_quiz_practice_opens():
    check_page(open_app("Quiz", quiz_mode="Practice"))


def test_quiz_exam_opens_and_starts():
    at = open_app("Quiz", quiz_mode="20-question exam")
    check_page(at)
    at.button(key="ex_start_btn").click().run()
    check_page(at)
    assert len(at.session_state["ex_qs"]) == 20


def test_about_opens():
    check_page(open_app("About & limits"))