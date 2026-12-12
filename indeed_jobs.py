"""
Fetch 0-7 day old remote/part-time/contract AI & full-stack jobs from Indeed
using agent-reach + proxy-routed HTTP (no Selenium/Playwright).
Excludes India, Pakistan, Bangladesh, and Sri Lanka.
"""

import csv
from datetime import datetime, timezone
import json
import re
from typing import Dict, List
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

from bs4 import BeautifulSoup

from config import BASE_DIR
from filters import is_excluded_country_text, is_excluded_domain
from proxy_http import ProxyRotator, StealthHttpClient

INDEED_JSON = BASE_DIR / "indeed_jobs_7d.json"
INDEED_CSV = BASE_DIR / "indeed_jobs_7d.csv"

DEFAULT_QUERIES = [
    "vibe coder remote",
    "AI product builder no code low code remote",
    "junior full stack AI developer remote",
    "AI prototyper Cursor Lovable v0 remote",
    "Shopify landing page developer part time remote",
]

SENIOR_EXCLUDE_RE = re.compile(
    r"\b(senior|sr\.?|lead|principal|staff|architect|director|vp|head of|5\+\s*years|6\+\s*years|7\+\s*years|8\+\s*years|10\+\s*years)\b",
    re.IGNORECASE,
)


def _is_within_7_days(text: str) -> bool:
    """Check if job snippet/date text indicates <= 7 days old."""
    t = (text or "").lower()
    if any(k in t for k in ("just posted", "today", "active today", "0 days ago", "hour ago", "hours ago")):
        return True
    m = re.search(r"\b(\d+)\s+days?\s+ago\b", t)
    if m:
        return int(m.group(1)) <= 7
    # If date not explicitly stated in search snippet, keep if fromage=7 was used
    return "days ago" not in t


def fetch_indeed_jobs(queries: List[str] = DEFAULT_QUERIES, limit_per_query: int = 8) -> List[Dict]:
    rotator = ProxyRotator()
    client = StealthHttpClient(rotator)
    jobs: List[Dict] = []
    seen_urls = set()

    for q in queries:
        print(f"Searching Indeed (0-7 days): {q!r}...")

        # 1. Try Indeed public search with fromage=7 via proxy-routed httpx
        indeed_url = f"https://www.indeed.com/jobs?q={quote_plus(q)}&l=Remote&fromage=7&sort=date"
        resp = client.get(indeed_url, retries=1)
        if resp and resp.text:
            soup = BeautifulSoup(resp.text, "lxml")
            for card in soup.select("div.job_seen_beacon, td.resultContent"):
                title_el = card.select_one("h2.jobTitle a, a.jcs-JobTitle")
                if not title_el:
                    continue
                title = title_el.get_text(" ", strip=True)
                href = title_el.get("href", "")
                url = f"https://www.indeed.com{href}" if href.startswith("/") else href
                if not url or url in seen_urls:
                    continue
                comp_el = card.select_one("[data-testid='company-name'], span.companyName")
                loc_el = card.select_one("[data-testid='text-location'], div.companyLocation")
                date_el = card.select_one("span.date, [data-testid='myJobsStateDate']")
                company = comp_el.get_text(" ", strip=True) if comp_el else ""
                location = loc_el.get_text(" ", strip=True) if loc_el else "Remote"
                posted = date_el.get_text(" ", strip=True) if date_el else "0-7 days"

                if is_excluded_country_text(f"{company} {location} {title}"):
                    continue
                if SENIOR_EXCLUDE_RE.search(title):
                    continue
                if not _is_within_7_days(posted):
                    continue

                seen_urls.add(url)
                jobs.append({
                    "title": title,
                    "company": company,
                    "location": location,
                    "posted": posted,
                    "url": url,
                    "query": q,
                    "source": "indeed_direct_fromage7",
                    "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
                })

        # 2. Complement with proxy-routed DuckDuckGo HTML search scoped to indeed.com/viewjob
        ddg_q = f'site:indeed.com/viewjob "{q}" ("just posted" OR "days ago" OR "today")'
        ddg_url = f"https://html.duckduckgo.com/html/?q={quote_plus(ddg_q)}"
        ddg_resp = client.get(ddg_url, retries=1)
        if ddg_resp and ddg_resp.text:
            ddg_soup = BeautifulSoup(ddg_resp.text, "lxml")
            for a in ddg_soup.select("a.result__a")[:limit_per_query]:
                href = a.get("href", "")
                if "uddg=" in href:
                    qs = parse_qs(urlparse(href).query)
                    href = unquote(qs.get("uddg", [""])[0])
                title = a.get_text(" ", strip=True)
                if not href.startswith("http") or href in seen_urls:
                    continue
                if is_excluded_domain(href) or is_excluded_country_text(f"{title} {href}"):
                    continue
                if SENIOR_EXCLUDE_RE.search(title):
                    continue

                seen_urls.add(href)
                jobs.append({
                    "title": title,
                    "company": "",
                    "location": "Remote / Foreign",
                    "posted": "0-7 days",
                    "url": href,
                    "query": q,
                    "source": "ddg_proxy_indeed",
                    "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
                })

    with open(INDEED_JSON, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)

    fieldnames = ["title", "company", "location", "posted", "url", "query", "source", "fetched_at_utc"]
    with open(INDEED_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for j in jobs:
            writer.writerow(j)

    print(f"Saved {len(jobs)} Indeed jobs (0-7 days old) -> {INDEED_JSON.name} & {INDEED_CSV.name}")
    return jobs


if __name__ == "__main__":
    fetch_indeed_jobs()
