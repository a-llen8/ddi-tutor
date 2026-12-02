from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.helpers import open_tab

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_pair_lookup_boxes_keep_their_text_when_the_tab_is_left():
    at = AppTest.from_file(APP, default_timeout=120)
    open_tab(at, "Pair lookup")
    at.run()
    at.text_input(key="lk_a").set_value("abacavir")
    at.text_input(key="lk_b").set_value("ixazomib")
    at.run()
    open_tab(at, "Flashcards")
    at.run()
    open_tab(at, "Pair lookup")
    at.run()
    assert at.text_input(key="lk_a").value == "abacavir"
    assert at.text_input(key="lk_b").value == "ixazomib"