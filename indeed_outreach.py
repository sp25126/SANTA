"""
Enrich the 27 Indeed (0-7 days old) jobs with company emails via agent-reach + proxy HTTP,
generate personalized emails asking for internships, full-time, or part-time,
and send via Gmail SMTP.
"""

import argparse
import json
import re
from typing import Dict, List

from config import BASE_DIR, CANDIDATE_PROFILE
from filters import is_excluded_country_text, is_excluded_domain
from mailer import send_drafts
from proxy_http import ProxyRotator, StealthHttpClient
from reach_enricher import _run_agent_reach, enrich_candidate

INDEED_JSON = BASE_DIR / "indeed_jobs_7d.json"
INDEED_LEADS_JSON = BASE_DIR / "indeed_leads_qualified.json"
INDEED_DRAFTS_JSON = BASE_DIR / "indeed_email_drafts.json"


def _extract_company_from_indeed_read(text: str, title: str) -> str:
    """Best-effort company name extraction from Indeed job page text."""
    # Look for common Indeed patterns like "Company: X" or lines right after title
    for line in (text or "").splitlines()[:25]:
        ln = line.strip()
        if not ln or len(ln) > 80:
            continue
        m = re.match(r"^(?:Company|Employer|Organization)\s*:\s*(.+)$", ln, re.IGNORECASE)
        if m:
            return m.group(1).strip()
    # Fallback: strip " - Remote - Indeed.com" from title
    clean = re.sub(r"\s*-\s*(Remote|United States|Indeed\.com).*$", "", title, flags=re.IGNORECASE).strip()
    return clean


def discover_indeed_company_emails() -> List[Dict]:
    if not INDEED_JSON.exists():
        print("No indeed_jobs_7d.json found. Run indeed_jobs.py first.")
        return []

    jobs = json.load(open(INDEED_JSON, "r", encoding="utf-8"))
    rotator = ProxyRotator()
    client = StealthHttpClient(rotator)
    qualified: List[Dict] = []
    seen_emails = set()

    for idx, job in enumerate(jobs, 1):
        url = job.get("url", "")
        title = job.get("title", "")
        if is_excluded_domain(url) or is_excluded_country_text(f"{title} {url}"):
            print(f"[{idx}/{len(jobs)}] - EXCLUDED (IN/PK/BD/LK): {title}")
            continue

        company = (job.get("company") or "").strip()
        if not company:
            res = _run_agent_reach(["web", "read", url], rotator)
            if res and res.get("ok"):
                txt = "\n".join((it.get("text") or "") for it in (res.get("items") or []))
                if is_excluded_country_text(txt[:4000]):
                    print(f"[{idx}/{len(jobs)}] - EXCLUDED (IN/PK/BD/LK): {title}")
                    continue
                company = _extract_company_from_indeed_read(txt, title)

        if not company:
            print(f"[{idx}/{len(jobs)}] . skipped (no_company_name): {title}")
            continue

        print(f"[{idx}/{len(jobs)}] Enriching {company} (for: {title})...")
        cand = {
            "first_name": "",
            "last_name": "",
            "full_name": f"{company} Hiring Team",
            "company": company,
            "position": title,
            "category": "hr",
            "csv_email": "",
        }
        enriched, reason = enrich_candidate(cand, client, rotator)
        if enriched and enriched["email"].lower() not in seen_emails:
            seen_emails.add(enriched["email"].lower())
            enriched["indeed_job_url"] = url
            enriched["indeed_job_title"] = title
            qualified.append(enriched)
            print(f"  + FOUND EMAIL: {enriched['email']} [{enriched['email_match_type']}]")
        else:
            print(f"  . skipped ({reason})")

        with open(INDEED_LEADS_JSON, "w", encoding="utf-8") as f:
            json.dump(qualified, f, indent=2, ensure_ascii=False)

    return qualified


def draft_indeed_emails(leads: List[Dict]) -> List[Dict]:
    drafts: List[Dict] = []
    for lead in leads:
        company = lead.get("company", "your team")
        job_title = lead.get("indeed_job_title") or lead.get("position") or "the open role"
        subject = f"Application for {job_title} (Internship / Full-time / Part-time) — Saumya Patel"
        body = f"""Hi {company} Hiring Team,

I saw your recent Indeed listing for {job_title} and wanted to reach out directly.

I'm Saumya Patel, an AI-native full-stack builder. I am completely dependent on AI IDEs to make full-stack web apps (React, Next.js, TypeScript, Node.js, Three.js, Shopify, and n8n/RAG workflows), which lets me ship production prototypes fast.

I built STAGE ({CANDIDATE_PROFILE['stage_url']}), a live website review & dev-handoff SaaS, along with Synapulse AI (enterprise ERP + AI assistant) and Neuromail.

I'm open to internships, full-time, or part-time roles.

Portfolio / CV: {CANDIDATE_PROFILE['portfolio']}
GitHub: {CANDIDATE_PROFILE['github']}

If you like my CV and think I could work with {company}, let's discuss in an interview.

Best,
{CANDIDATE_PROFILE['name']}"""

        drafts.append({
            "to_email": lead["email"],
            "to_name": f"{company} Hiring Team",
            "company": company,
            "category": "indeed_job",
            "subject": subject,
            "body": body,
        })

    with open(INDEED_DRAFTS_JSON, "w", encoding="utf-8") as f:
        json.dump(drafts, f, indent=2, ensure_ascii=False)
    return drafts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--send-live", action="store_true", help="Send emails live via Gmail SMTP")
    args = parser.parse_args()

    leads = discover_indeed_company_emails()
    print(f"\nFound {len(leads)} qualified Indeed companies with valid emails.")
    drafts = draft_indeed_emails(leads)
    if drafts:
        res = send_drafts(drafts, max_send=25, dry_run=not args.send_live)
        print("Send summary:", res)


if __name__ == "__main__":
    main()
