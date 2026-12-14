"""Preview or submit an AI Learning Digest edition."""

import argparse
import json
import os
import smtplib
import ssl
import sys
from email.message import EmailMessage
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


def render(edition):
    window = edition["window"]
    items = edition["items"]
    if not window.strip() or not isinstance(items, list):
        raise ValueError("Provide a coverage window and an items array.")

    plain = ["AI Learning Digest", window]
    sections = []
    if len(items) < 3:
        notice = {
            0: "No significant, confirmed AI developments in this window.",
            1: "Only one development met the bar in this window.",
            2: "Only two developments met the bar in this window.",
        }[len(items)]
        plain.append(notice)
        sections.append(f'<p style="margin:0;padding:22px 0;">{notice}</p>')

    for item in items:
        headline, summary, why = (item[key] for key in ("headline", "summary", "why"))
        if not all(value.strip() for value in (headline, summary, why)) or not item["sources"]:
            raise ValueError("Each item needs a headline, summary, why it matters, and at least one source.")
        plain.extend([headline, summary, f"Why it matters: {why}"])
        links = []
        for source in item["sources"]:
            url = source["url"]
            parts = urlsplit(url)
            if parts.scheme not in ("https", "http") or not parts.hostname or any(c.isspace() for c in url):
                raise ValueError("Source links must be absolute HTTP or HTTPS URLs without whitespace.")
            if not all(source[key].strip() for key in ("title", "publisher", "date")):
                raise ValueError("Each source needs a title, publisher, and publication date.")
            credit = f'{source["publisher"]} · {source["date"]}'
            plain.append(f'Read: {source["title"]} ({credit})\n{url}')
            links.append(f'<p style="margin:10px 0 0;font-size:15px;line-height:1.5;color:#49596a;">'
                         f'<a href="{escape(url)}" style="color:#174e9b;text-decoration:underline;">'
                         f'{escape(source["title"])}</a><br>{escape(credit)}</p>')
        sections.append(f'''<div style="border-top:1px solid #d9e1e9;padding:22px 0;">
<h2 style="margin:0 0 8px;font-size:22px;line-height:1.25;">{escape(headline)}</h2>
<p style="margin:0 0 8px;">{escape(summary)}</p>
<p style="margin:0;"><strong>Why it matters:</strong> {escape(why)}</p>
{"".join(links)}
</div>''')

    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI Learning Digest</title></head>
<body style="margin:0;background-color:#edf1f5;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#edf1f5">
<tr><td align="center" style="padding:16px 12px;">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ffffff" style="max-width:600px;">
<tr><td style="padding:24px 20px 4px;text-align:left;color:#182832;font-family:Arial,sans-serif;font-size:16px;line-height:1.55;overflow-wrap:anywhere;">
<h1 style="margin:0;font-size:30px;line-height:1.15;">AI Learning Digest</h1>
<p style="margin:8px 0 20px;font-size:14px;color:#49596a;">{escape(window)}</p>
{"".join(sections)}
</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table>
</body></html>'''
    return "\n\n".join(plain) + "\n", html


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", type=Path, metavar="DIR", help="Write newsletter.html and newsletter.txt without sending.")
    mode.add_argument("--send", action="store_true", help="Submit the edition only after delivery has been authorized.")
    parser.add_argument("subject")
    parser.add_argument("edition_json", type=Path)
    args = parser.parse_args()
    try:
        plain, html = render(json.loads(args.edition_json.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(f"Invalid edition: {error}")
    if args.preview is not None:
        args.preview.mkdir(parents=True, exist_ok=True)
        (args.preview / "newsletter.html").write_text(html, encoding="utf-8")
        (args.preview / "newsletter.txt").write_text(plain, encoding="utf-8")
        return 0

    missing = [key for key in ("SENDER_EMAIL", "SMTP_HOST", "SMTP_PASSWORD") if not os.environ.get(key)]
    if missing:
        parser.exit(1, "Missing SMTP configuration: " + ", ".join(missing) + "\n")

    message = EmailMessage()
    message["From"] = os.environ["SENDER_EMAIL"]
    message["To"] = "guithutuantran@gmail.com"
    message["Subject"] = args.subject
    message.set_content(plain)
    message.add_alternative(html, subtype="html")

    host = os.environ["SMTP_HOST"]
    port = int(os.environ.get("SMTP_PORT") or "587")
    tls = ssl.create_default_context()
    submitting = False
    try:
        server = (smtplib.SMTP_SSL(host, port, timeout=30, context=tls)
                  if port == 465 else smtplib.SMTP(host, port, timeout=30))
        # Do not let a failed QUIT mask success after the server accepted the message.
        try:
            if port != 465:
                server.starttls(context=tls)
            server.login(os.environ.get("SMTP_USER") or message["From"], os.environ["SMTP_PASSWORD"])
            submitting = True
            server.send_message(message)
        finally:
            server.close()
    except (OSError, smtplib.SMTPException):
        if submitting:
            print("SMTP submission not confirmed. Check with the sender or recipient before retrying.", file=sys.stderr)
        else:
            print("SMTP connection or authentication failed. No message submitted.", file=sys.stderr)
        return 1
    print("SMTP server accepted the newsletter.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
