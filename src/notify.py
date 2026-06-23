"""Notify step: email the briefing (report + charts + audio), and failure alerts."""
import os
import ssl
import smtplib
import mimetypes
from email.message import EmailMessage

from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
EMAIL_TO = os.getenv("EMAIL_TO") or SMTP_USER


def _send(msg):
    msg["From"] = SMTP_USER
    msg["To"] = EMAIL_TO
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.starttls(context=ssl.create_default_context())
        s.login(SMTP_USER, SMTP_PASSWORD)
        s.send_message(msg)


def _attach(msg, path):
    if not os.path.exists(path):
        return
    ctype, _ = mimetypes.guess_type(path)
    maintype, subtype = (ctype or "application/octet-stream").split("/", 1)
    with open(path, "rb") as f:
        msg.add_attachment(f.read(), maintype=maintype, subtype=subtype,
                           filename=os.path.basename(path))


def send_briefing(html_path, audio_path, chart_paths=()):
    msg = EmailMessage()
    msg["Subject"] = "DAX Pre-Market Briefing"
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    msg.set_content("Your DAX pre-market briefing is attached. "
                    "Open the report attachment, or enable HTML to view it inline.")
    msg.add_alternative(html, subtype="html")
    for p in (audio_path, *chart_paths):
        _attach(msg, p)
    _send(msg)
    print(f"Briefing emailed to {EMAIL_TO}")


def send_failure_alert(error):
    msg = EmailMessage()
    msg["Subject"] = "DAX pipeline FAILED"
    msg.set_content(f"The pipeline failed.\n\n{error}")
    _send(msg)
    print(f"Failure alert emailed to {EMAIL_TO}")


if __name__ == "__main__":
    from src import visualize, briefing
    charts = visualize.make_charts()
    html_path, audio_path = briefing.build_briefing()
    send_briefing(html_path, audio_path, charts)
