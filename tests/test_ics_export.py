from webinar import ics_export
from webinar.models import Webinar


def test_missing_end_time_gets_valid_one_hour_duration():
    webinar = Webinar(
        source="talkit",
        title="테스트 웨비나",
        url="https://example.com/event",
        start_kst="2026-08-20T14:00:00+09:00",
    )
    lines = ics_export._event_lines(webinar, "20260817T000000Z")
    assert "DTSTART:20260820T050000Z" in lines
    assert "DTEND:20260820T060000Z" in lines


def test_ics_text_escaping_and_long_utf8_lines():
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from unittest.mock import patch

    webinar = Webinar(
        source="test",
        title="한글" * 60 + "\r\nEND:VEVENT\rcontinued\nlast",
        url="https://example.com/path?a=1,2;b=3",
        start_kst="2026-08-20T14:00:00+09:00",
        host="테스트" * 30,
    )
    with TemporaryDirectory() as temp:
        path = Path(temp) / "feed.ics"
        with patch.object(ics_export.storage, "load_webinars", return_value=[webinar]), \
             patch.object(ics_export.storage, "is_upcoming", return_value=True), \
             patch.object(ics_export, "DOCS_DIR", Path(temp)):
            contents = ics_export.export(path)
        assert path.read_bytes() == contents.encode("utf-8")
    assert all(len(line.encode("utf-8")) <= 75 for line in contents.split("\r\n"))
    unfolded = contents.replace("\r\n ", "")
    assert "SUMMARY:[웨비나] " + "한글" * 60 + r"\nEND:VEVENT\ncontinued\nlast" in unfolded
    assert unfolded.count("\r\nEND:VEVENT\r\n") == 1
    assert "URL:https://example.com/path?a=1,2;b=3\r\n" in unfolded


def test_url_with_line_break_not_emitted():
    webinar = Webinar(source="test", title="test", url="https://example.com/\r\nX-TEST:1",
                      start_kst="2026-08-20T14:00:00+09:00")
    lines = ics_export._event_lines(webinar, "20260817T000000Z")
    assert not any(line.startswith("URL:") for line in lines)
    assert all("\r" not in line and "\n" not in line for line in lines)
