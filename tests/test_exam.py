"""The 20-question exam: balanced draw, no going back, a score per level at the end."""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from ml.common_deck import common_drugs
from ml.exam import EXAM_LENGTH, draw_exam, format_time, score_exam

APP = str(Path(__file__).resolve().parent.parent / "app.py")
COMMON = common_drugs(pd.read_csv("data/app/medicines.csv.gz"))


def table(major, moderate, minor, unknown=0):
    sev = ["Major"] * major + ["Moderate"] * moderate + ["Minor"] * minor + ["Unknown"] * unknown
    n = len(sev)
    return pd.DataFrame({"drug_a": [f"a{i}" for i in range(n)],
                         "drug_b": [f"b{i}" for i in range(n)], "severity": sev})


def test_draw_is_balanced_7_7_6_with_no_repeat_and_no_unknown():
    pairs = table(500, 5000, 40, unknown=300)
    short_level = set()
    for seed in range(30):
        qs = draw_exam(pairs, np.random.default_rng(seed))
        assert len(qs) == EXAM_LENGTH
        assert len({(a, b) for a, b, _ in qs}) == EXAM_LENGTH
        counts = {lv: sum(1 for *_, s in qs if s == lv) for lv in ("Major", "Moderate", "Minor")}
        assert sorted(counts.values()) == [6, 7, 7]
        assert all(s != "Unknown" for *_, s in qs)
        short_level.add(min(counts, key=counts.get))
    assert short_level == {"Major", "Moderate", "Minor"}


def test_draw_tops_up_from_other_levels_when_a_pool_is_small():
    qs = draw_exam(table(100, 100, 2), np.random.default_rng(0))
    assert len(qs) == 20
    assert sum(1 for *_, s in qs if s == "Minor") == 2


def test_draw_returns_fewer_when_there_are_not_enough_pairs():
    assert len(draw_exam(table(3, 2, 1), np.random.default_rng(0))) == 6


def test_draw_without_graded_pairs_raises():
    with pytest.raises(ValueError):
        draw_exam(table(0, 0, 0, unknown=5), np.random.default_rng(0))


def test_score_exam_counts_each_level_and_lists_misses():
    qs = [("a", "b", "Major"), ("c", "d", "Major"), ("e", "f", "Minor")]
    r = score_exam(qs, ["Major", "Minor", "Minor"])
    assert r["right"] == 2 and r["total"] == 3
    assert r["by_level"] == {"Major": (1, 2), "Minor": (1, 1)}
    assert r["wrong"] == [("c", "d", "Major", "Minor")]


def test_format_time():
    assert format_time(0) == "0:00" and format_time(65.4) == "1:05" and format_time(-3) == "0:00"


def page_text(at):
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    parts += [i.value for i in at.success] + [i.value for i in at.error]
    return re.sub(r"<style>.*?</style>", "", " ".join(parts), flags=re.S)


def start_exam(deck=None):
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["main_tabs"] = "Quiz"
    at.session_state["quiz_mode"] = f"{EXAM_LENGTH}-question exam"
    if deck:
        at.session_state["ex_deck"] = deck
    at.run()
    at.button(key="ex_start_btn").click().run()
    return at


def test_default_quiz_mode_is_still_practice():
    at = AppTest.from_file(APP, default_timeout=120)
    at.session_state["main_tabs"] = "Quiz"
    at.run()
    assert not at.exception
    assert at.radio(key="quiz_mode").value == "Practice"
    assert at.button[0].label == "Check answer"


def test_exam_runs_20_questions_then_scores_each_level_and_leaves_flashcards_alone():
    at = start_exam()
    assert not at.exception
    qs = at.session_state["ex_qs"]
    assert len(qs) == 20
    assert all(a.lower() in COMMON and b.lower() in COMMON for a, b, _ in qs)
    expected_right = 0
    for i, (_a, _b, truth) in enumerate(qs):
        assert "Question %d of 20" % (i + 1) in page_text(at)
        with pytest.raises(KeyError):
            at.radio(key=f"ex_guess_{i + 1}")
        answer = truth if i < 12 else ("Major" if truth != "Major" else "Minor")
        expected_right += answer == truth
        at.radio(key=f"ex_guess_{i}").set_value(answer).run()
        at.button(key="ex_submit").click().run()
        assert not at.exception
        if i < 19:
            assert "DDInter says" not in page_text(at)
    text = page_text(at)
    assert f"{expected_right} / 20" in text
    assert "Time taken:" in text and "Score for each severity level" in text
    assert "DDInter says" in text
    assert "fc_cards" not in at.session_state


def test_exam_from_all_graded_pairs_and_restart():
    at = start_exam("All graded pairs")
    assert at.session_state["ex_deck_used"] == "All graded pairs"
    for i in range(20):
        at.radio(key=f"ex_guess_{i}").set_value("Major").run()
        at.button(key="ex_submit").click().run()
    assert "Time taken:" in page_text(at)
    at.button(key="ex_again").click().run()
    assert not at.exception
    assert "ex_qs" not in at.session_state
    assert at.button(key="ex_start_btn") is not None


def test_exam_mode_survives_leaving_the_tab():
    at = start_exam()
    at.session_state["main_tabs"] = "Flashcards"
    at.run()
    at.session_state["main_tabs"] = "Quiz"
    at.run()
    assert at.radio(key="quiz_mode").value == "20-question exam"
    assert len(at.session_state["ex_qs"]) == 20