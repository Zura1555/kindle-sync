# AI Learning Digest

The [Amp schedule](https://ampcode.com/threads/T-01a24ae4-7495-7146-9a86-6fe2a3581ac7) prepares an email every two days. The schedule prompt owns the research window, editorial rules, and delivery authorization. The old book, PDF, notes, and `state.json` are an archive and do not drive or receive updates from the newsletter.

The sender uses the project's existing SMTP configuration: `SENDER_EMAIL`, `SMTP_HOST`, `SMTP_PASSWORD`, and optional `SMTP_USER` and `SMTP_PORT`. The sender uses encrypted SMTP: implicit TLS on port 465, STARTTLS otherwise (default 587). If credentials need replacing, enter the app password for the existing mail account in the project's Amp secrets as `SMTP_PASSWORD` using Amp's masked entry dialog. Do not put credentials in the repo or in chat.

The helper renders HTML and plain text from the same edition JSON. Supply `window` (the coverage period as displayed) and `items` in importance order. Each item has `headline`, `summary`, `why`, and a `sources` list. Each source has `title`, `publisher`, `date`, and `url`. Use an empty `items` list for a verified quiet period.

Run `python3 ai-digest/send_newsletter.py --preview "$preview_dir" "$subject" "$edition_json"` to write `newsletter.html` and `newsletter.txt` without connecting to SMTP. The schedule uses `--send` instead to submit both versions as alternatives in one email. A server acceptance confirms submission only. If submission is uncertain, check provider acceptance before attempting a resend.
