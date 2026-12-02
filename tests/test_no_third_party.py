"""The page makes no request to another site: no font import, no remote url()."""
import re
from pathlib import Path

from streamlit.testing.v1 import AppTest

from ui_theme import CSS

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_css_loads_nothing_from_other_sites():
    assert "@import" not in CSS
    assert "googleapis" not in CSS and "gstatic" not in CSS
    remote = re.findall(r"url\(\s*['\"]?(https?://[^)'\"]+)", CSS)
    assert remote == []


def test_rendered_page_has_no_font_request():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "<style>" in page
    assert "fonts.googleapis.com" not in page
    assert "@import" not in page