"""
Main CLI entrypoint for the LinkedIn Connections -> Foreign Agency/Referrer/HR
real-email discovery, drafting, and outreach pipeline.

Usage:
  python run_pipeline.py --discover --limit 25
  python run_pipeline.py --draft
  python run_pipeline.py --send-dry
  python run_pipeline.py --send-live --max-send 15
  python run_pipeline.py --stats
"""

import argparse
from collections import Counter
import csv
import json
from typing import Dict, List

from config import (
    DAILY_EMAIL_LIMIT,
    EMAIL_DRAFTS_HTML,
    EMAIL_DRAFTS_JSON,
    EXCLUDED_LOG_JSON,
    QUALIFIED_LEADS_CSV,
    QUALIFIED_LEADS_JSON,
    SENT_LOG_JSON,
)
from email_writer import generate_drafts
from filters import load_and_prefilter_connections
from free_proxies import refresh_free_proxies
from mailer import send_drafts
from proxy_http import ProxyRotator, StealthHttpClient
from reach_enricher import enrich_candidate


def _save_qualified_csv(leads: List[Dict]) -> None:
    fieldnames = [
        "full_name", "category", "email", "email_match_type", "email_confidence_score",
        "company", "position", "company_website", "linkedin_url", "connected_on",
    ]
    with open(QUALIFIED_LEADS_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead)


def cmd_discover(limit: int, resume: bool) -> None:
    candidates, excluded = load_and_prefilter_connections()
    rotator = ProxyRotator()
    client = StealthHttpClient(rotator)

    print(f"CSV pre-filter: {len(excluded)} IN/PK/BD/LK excluded | {len(candidates)} candidate rows to inspect")
    print(f"Proxy pool: {len(rotator.proxies)} proxies loaded from proxies.txt")

    existing_leads: List[Dict] = []
    seen_keys = set()
    if resume and QUALIFIED_LEADS_JSON.exists():
        with open(QUALIFIED_LEADS_JSON, "r", encoding="utf-8") as f:
            existing_leads = json.load(f)
        seen_keys = {(l.get("full_name", ""), l.get("company", "")) for l in existing_leads}
        print(f"Resuming with {len(existing_leads)} already-qualified leads.")

    qualified = list(existing_leads)
    runtime_excluded = list(excluded)
    processed = 0

    for cand in candidates:
        if processed >= limit:
            break
        key = (cand["full_name"], cand["company"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        processed += 1

        print(f"[{processed}/{limit}] Checking {cand['full_name']} @ {cand['company']} ({cand['category']})...")
        enriched, reason = enrich_candidate(cand, client, rotator)
        if enriched:
            qualified.append(enriched)
            print(f"  + FOUND REAL EMAIL: {enriched['email']} [{enriched['email_match_type']}]")
        else:
            if reason and reason.startswith("excluded:"):
                runtime_excluded.append({
                    "name": cand["full_name"],
                    "company": cand["company"],
                    "position": cand["position"],
                    "reason": reason,
                })
                print(f"  - EXCLUDED (IN/PK/BD/LK): {reason}")
            else:
                print(f"  . skipped ({reason})")

        # Persist incrementally so progress is never lost
        with open(QUALIFIED_LEADS_JSON, "w", encoding="utf-8") as f:
            json.dump(qualified, f, indent=2, ensure_ascii=False)
        _save_qualified_csv(qualified)
        with open(EXCLUDED_LOG_JSON, "w", encoding="utf-8") as f:
            json.dump(runtime_excluded, f, indent=2, ensure_ascii=False)

    print(
        f"\nDiscovery complete: {len(qualified)} qualified foreign leads with real emails "
        f"(excluded {len(runtime_excluded)} IN/PK/BD/LK entries, not counted)."
    )


def cmd_draft() -> None:
    if not QUALIFIED_LEADS_JSON.exists():
        print("No leads_qualified.json found. Run --discover first.")
        return
    with open(QUALIFIED_LEADS_JSON, "r", encoding="utf-8") as f:
        leads = json.load(f)
    drafts = generate_drafts(leads)
    print(f"Generated {len(drafts)} personalized email drafts -> {EMAIL_DRAFTS_JSON.name} & {EMAIL_DRAFTS_HTML.name}")


def cmd_send(live: bool, max_send: int) -> None:
    if not EMAIL_DRAFTS_JSON.exists():
        print("No email_drafts.json found. Run --draft first.")
        return
    with open(EMAIL_DRAFTS_JSON, "r", encoding="utf-8") as f:
        drafts = json.load(f)
    res = send_drafts(drafts, max_send=max_send, dry_run=not live)
    print("Send summary:", res)


def cmd_stats() -> None:
    qual = json.loads(QUALIFIED_LEADS_JSON.read_text(encoding="utf-8")) if QUALIFIED_LEADS_JSON.exists() else []
    excl = json.loads(EXCLUDED_LOG_JSON.read_text(encoding="utf-8")) if EXCLUDED_LOG_JSON.exists() else []
    drafts = json.loads(EMAIL_DRAFTS_JSON.read_text(encoding="utf-8")) if EMAIL_DRAFTS_JSON.exists() else []
    sent = json.loads(SENT_LOG_JSON.read_text(encoding="utf-8")) if SENT_LOG_JSON.exists() else []

    print("=== Pipeline Stats ===")
    print(f"Excluded (IN/PK/BD/LK, not counted): {len(excl)}")
    print(f"Qualified foreign leads with real email: {len(qual)} {dict(Counter(l.get('category') for l in qual))}")
    print(f"Drafted emails: {len(drafts)}")
    print(f"Sent emails: {len(sent)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Foreign Agency/Referrer/HR Real-Email Outreach Pipeline")
    parser.add_argument("--refresh-proxies", action="store_true", help="Fetch & validate free public proxies into proxies.txt")
    parser.add_argument("--discover", action="store_true", help="Filter CSV & discover real emails via agent-reach + proxy HTTP")
    parser.add_argument("--limit", type=int, default=20, help="Max candidates to inspect per --discover run")
    parser.add_argument("--no-resume", action="store_true", help="Start fresh instead of resuming leads_qualified.json")
    parser.add_argument("--draft", action="store_true", help="Generate curiosity-driven email drafts + HTML preview")
    parser.add_argument("--send-dry", action="store_true", help="Preview queued sends without sending")
    parser.add_argument("--send-live", action="store_true", help="Actually send queued emails via Gmail SMTP")
    parser.add_argument("--max-send", type=int, default=DAILY_EMAIL_LIMIT, help="Max emails to send in one run")
    parser.add_argument("--stats", action="store_true", help="Show pipeline counts")

    args = parser.parse_args()
    if args.refresh_proxies:
        refresh_free_proxies()
    if args.discover:
        cmd_discover(limit=args.limit, resume=not args.no_resume)
    if args.draft:
        cmd_draft()
    if args.send_dry:
        cmd_send(live=False, max_send=args.max_send)
    if args.send_live:
        cmd_send(live=True, max_send=args.max_send)
    if args.stats or not any([args.refresh_proxies, args.discover, args.draft, args.send_dry, args.send_live]):
        cmd_stats()


if __name__ == "__main__":
    main()
