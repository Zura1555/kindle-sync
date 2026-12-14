import json
import runpy
import sys
from email import policy
from email.parser import BytesParser
from pathlib import Path
from unittest.mock import Mock

import pytest
from bs4 import BeautifulSoup


HELPER = Path(__file__).resolve().parents[1] / "ai-digest/send_newsletter.py"


@pytest.mark.parametrize("count", [0, 2, 4])
def test_newsletter_alternatives(tmp_path, monkeypatch, count):
    window = "Coverage: Dec 6–8, 17:27 Vietnam time"
    urls = [f"https://example.test/news/{i}?a=1&b=2" for i in range(count)]
    headings = [f"Research & tools <{i}>" for i in range(count)]
    edition = {"window": window, "items": [
        {"headline": headline, "summary": "What changed.", "why": "Who benefits.", "sources": [
            {"title": f"Full report {i}", "publisher": "Research Lab", "date": "2026-12-07", "url": url},
        ]} for i, (headline, url) in enumerate(zip(headings, urls))
    ]}
    edition_file = tmp_path / "edition.json"
    edition_file.write_text(json.dumps(edition), encoding="utf-8")
    subject = "AI Learning Digest | 2026-12-08"
    smtp = Mock()
    monkeypatch.setattr("smtplib.SMTP", smtp)
    monkeypatch.setattr("smtplib.SMTP_SSL", smtp)
    for key in ("SENDER_EMAIL", "SMTP_HOST", "SMTP_PASSWORD", "SMTP_PORT", "SMTP_USER"):
        monkeypatch.delenv(key, raising=False)
    main = runpy.run_path(str(HELPER))["main"]
    monkeypatch.setattr(sys, "argv", [str(HELPER), "--preview", str(tmp_path), subject, str(edition_file)])
    assert main() == 0
    smtp.assert_not_called()

    monkeypatch.setenv("SENDER_EMAIL", "sender@example.test")
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PASSWORD", "test-only")
    monkeypatch.setattr(sys, "argv", [str(HELPER), "--send", subject, str(edition_file)])
    assert main() == 0
    send = smtp.return_value.send_message
    send.assert_called_once()
    parsed = BytesParser(policy=policy.default).parsebytes(send.call_args.args[0].as_bytes(policy=policy.SMTP))
    assert parsed["Subject"] == subject
    assert parsed.get_content_type() == "multipart/alternative"
    assert [part.get_content_type() for part in parsed.iter_parts()] == ["text/plain", "text/html"]
    plain, html = [part.get_content().replace("\r\n", "\n").rstrip() for part in parsed.iter_parts()]
    assert plain == (tmp_path / "newsletter.txt").read_text(encoding="utf-8").rstrip()
    assert html == (tmp_path / "newsletter.html").read_text(encoding="utf-8").rstrip()
    page = BeautifulSoup(html, "html.parser")
    assert [link["href"] for link in page.select("a")] == urls
    assert [heading.get_text() for heading in page.select("h2")] == headings
    assert [line for line in plain.splitlines() if line.startswith("https://")] == urls
    assert window in page.get_text() and window in plain
    if count < 3:
        notice = ("Only two developments met the bar" if count else "No significant, confirmed AI developments")
        assert notice in page.get_text() and notice in plain
