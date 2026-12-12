"""
Safe SMTP mailer with deduplication (sent_log.json), daily cap,
human-like pacing, and dry-run protection.
"""

from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
import json
import os
import random
import smtplib
import time
from typing import Dict, List, Set

from dotenv import load_dotenv

from config import (
    CANDIDATE_PROFILE,
    DAILY_EMAIL_LIMIT,
    ENV_FILE,
    SEND_MAX_DELAY_SECONDS,
    SEND_MIN_DELAY_SECONDS,
    SENT_LOG_JSON,
)


def _load_sent_log() -> List[Dict]:
    if not SENT_LOG_JSON.exists():
        return []
    with open(SENT_LOG_JSON, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_sent_log(entries: List[Dict]) -> None:
    with open(SENT_LOG_JSON, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)


def send_drafts(drafts: List[Dict], max_send: int = DAILY_EMAIL_LIMIT, dry_run: bool = True) -> Dict[str, int]:
    """
    Send drafted emails via SMTP (Gmail App Password) or simulate in dry_run mode.
    """
    load_dotenv(ENV_FILE)

    sent_log = _load_sent_log()
    already_sent: Set[str] = {entry["to_email"].lower() for entry in sent_log}

    queue = [d for d in drafts if d["to_email"].lower() not in already_sent][:max_send]
    if not queue:
        print("No unsent drafts in queue.")
        return {"attempted": 0, "sent": 0, "skipped_already_sent": len(drafts)}

    if dry_run:
        print(f"[DRY RUN] Would send {len(queue)} emails (set --send-live to send for real):")
        for idx, d in enumerate(queue, 1):
            print(f"  {idx}. TO: {d['to_email']} ({d['company']} | {d['category']}) | SUBJ: {d['subject']}")
        return {"attempted": len(queue), "sent": 0, "dry_run": len(queue)}

    smtp_email = os.getenv("SMTP_EMAIL") or CANDIDATE_PROFILE["email"]
    smtp_pass = os.getenv("SMTP_APP_PASSWORD", "").strip()
    sender_name = os.getenv("SENDER_NAME") or CANDIDATE_PROFILE["name"]
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    if not smtp_pass:
        raise RuntimeError(
            "SMTP_APP_PASSWORD is missing in .env. Create a Gmail App Password and add it to .env before using --send-live."
        )

    sent_count = 0
    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.ehlo()
        server.starttls()
        server.ehlo()
        server.login(smtp_email, smtp_pass)

        for idx, d in enumerate(queue, 1):
            msg = EmailMessage()
            msg["From"] = f"{sender_name} <{smtp_email}>"
            msg["To"] = d["to_email"]
            msg["Subject"] = d["subject"]
            msg["Reply-To"] = smtp_email
            msg.set_content(d["body"])
            if d.get("attach_path") and Path(d["attach_path"]).exists():
                p = Path(d["attach_path"])
                msg.add_attachment(p.read_bytes(), maintype="application", subtype="pdf", filename=p.name)

            server.send_message(msg)
            sent_count += 1
            print(f"[{idx}/{len(queue)}] Sent to {d['to_email']} ({d['company']})")

            sent_log.append({
                "to_email": d["to_email"],
                "to_name": d.get("to_name", ""),
                "company": d.get("company", ""),
                "category": d.get("category", ""),
                "subject": d["subject"],
                "sent_at_utc": datetime.now(timezone.utc).isoformat(),
            })
            _save_sent_log(sent_log)

            if idx < len(queue):
                delay = random.uniform(SEND_MIN_DELAY_SECONDS, SEND_MAX_DELAY_SECONDS)
                print(f"  Waiting {delay:.1f}s before next send...")
                time.sleep(delay)

    return {"attempted": len(queue), "sent": sent_count}
