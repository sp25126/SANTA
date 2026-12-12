"""
Agent-Reach + proxy-routed HTTP enrichment pipeline.
Finds company websites, verifies they are NOT in India/Pakistan/Bangladesh/Sri Lanka,
scrapes contact/team/about pages (without Selenium/Playwright), and extracts ONLY real
non-generic personal/work emails.
"""

import json
import random
import re
import subprocess
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import dns.resolver
from urllib.parse import parse_qs, unquote

from filters import (
    is_excluded_country_text,
    is_excluded_domain,
    is_valid_personal_email,
)
from proxy_http import ProxyRotator, StealthHttpClient

RAW_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
OBFUSCATED_EMAIL_RE = re.compile(
    r"([a-zA-Z0-9._%+-]+)\s*(?:\[at\]|\(at\)|\sat\s)\s*([a-zA-Z0-9.-]+)\s*(?:\[dot\]|\(dot\)|\sdot\s|\.)\s*([a-zA-Z]{2,})",
    re.IGNORECASE,
)

CONTACT_PATHS = (
    "/careers",
    "/jobs",
    "/contact",
    "/contact-us",
    "/about",
    "/about-us",
    "/team",
    "/our-team",
    "/people",
    "/imprint",
    "/legal",
)

SOCIAL_OR_AGGREGATOR_DOMAINS = (
    "linkedin.com", "facebook.com", "instagram.com", "twitter.com", "x.com",
    "youtube.com", "github.com", "crunchbase.com", "glassdoor.com", "indeed.com",
    "clutch.co", "goodfirms.co", "g2.com", "bloomberg.com", "wikipedia.org",
    "yelp.com", "zoominfo.com", "apollo.io", "rocketreach.co", "pitchbook.com",
)


def _run_agent_reach(args: List[str], rotator: ProxyRotator, timeout: int = 25) -> Optional[dict]:
    """Invoke `agent-reach` CLI with rotated proxy env and parse JSON output."""
    cmd = ["agent-reach", *args]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        stdout = (proc.stdout or "").strip()
        if not stdout:
            return None
        # agent-reach outputs single-line JSON
        for line in reversed(stdout.splitlines()):
            line = line.strip()
            if line.startswith("{"):
                data = json.loads(line)
                if not data.get("ok"):
                    err_code = (data.get("error") or {}).get("code", "")
                    if err_code in ("PLATFORM_BLOCKED", "RATE_LIMITED"):
                        print(f"  [circuit-breaker] agent-reach returned {err_code}; pausing 15s")
                        time.sleep(15)
                return data
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        return None
    return None


def _has_mx_record(domain: str) -> bool:
    """Verify domain has valid MX records to receive email."""
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=5.0)
        return len(answers) > 0
    except Exception:
        return False


def _extract_emails_from_text(text: str) -> List[str]:
    """Extract and de-obfuscate emails, keeping ONLY real non-generic emails."""
    found = set()
    for match in RAW_EMAIL_RE.findall(text or ""):
        e = match.strip(".,;:!?\"'()[]<>").lower()
        if is_valid_personal_email(e):
            found.add(e)

    for local, dom_part, tld in OBFUSCATED_EMAIL_RE.findall(text or ""):
        e = f"{local}@{dom_part}.{tld}".lower()
        if is_valid_personal_email(e):
            found.add(e)

    return sorted(found)


def _extract_emails_and_links_from_html(html: str, base_url: str) -> Tuple[List[str], List[str], str]:
    """Parse HTML for mailto links, visible emails, contact/team subpage links, and clean text."""
    soup = BeautifulSoup(html, "lxml")

    emails = set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.lower().startswith("mailto:"):
            raw = href[7:].split("?")[0].strip().lower()
            if is_valid_personal_email(raw):
                emails.add(raw)

    # Collect promising internal contact/team links
    base_netloc = urlparse(base_url).netloc.lower()
    subpages = []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        text_l = (a.get_text(" ", strip=True) or "").lower()
        href_l = href.lower()
        if any(k in href_l or k in text_l for k in ("contact", "about", "team", "people", "imprint", "connect")):
            full = urljoin(base_url, href).split("#")[0]
            parsed = urlparse(full)
            if parsed.scheme in ("http", "https") and parsed.netloc.lower() == base_netloc:
                if full not in subpages:
                    subpages.append(full)

    # Remove script/style noise before text extraction
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    clean_text = soup.get_text(" ", strip=True)

    for e in _extract_emails_from_text(clean_text):
        emails.add(e)

    return sorted(emails), subpages[:6], clean_text


def _ddg_search_website(company: str, client: StealthHttpClient) -> Tuple[Optional[str], str, Optional[str]]:
    """Free DuckDuckGo HTML search fallback routed through StealthHttpClient + proxies.txt."""
    from urllib.parse import quote_plus
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(company + ' official website')}"
    resp = client.get(url, retries=1)
    if not resp or not resp.text:
        return None, "", None

    soup = BeautifulSoup(resp.text, "lxml")
    blob_parts = []
    candidate_url = None
    for a in soup.select("a.result__a"):
        href = a.get("href", "")
        title = a.get_text(" ", strip=True)
        # DuckDuckGo wraps URLs in //duckduckgo.com/l/?uddg=...
        if "uddg=" in href:
            qs = parse_qs(urlparse(href).query)
            href = unquote(qs.get("uddg", [""])[0])
        if not href.startswith("http"):
            continue
        blob_parts.append(f"{title} {href}")
        netloc = urlparse(href).netloc.lower()
        if any(agg in netloc for agg in SOCIAL_OR_AGGREGATOR_DOMAINS):
            continue
        if is_excluded_domain(netloc):
            return None, " ".join(blob_parts), f"ddg_domain_tld:{netloc}"
        if not candidate_url:
            parsed = urlparse(href)
            candidate_url = f"{parsed.scheme}://{parsed.netloc}"

    blob = " ".join(blob_parts)
    excl = is_excluded_country_text(blob)
    if excl:
        return None, blob, f"ddg_snippet:{excl}"
    return candidate_url, blob, None


def _pick_company_website(company: str, rotator: ProxyRotator, client: Optional[StealthHttpClient] = None) -> Tuple[Optional[str], str, Optional[str]]:
    """
    Use `agent-reach web search` (with free DuckDuckGo proxy-routed fallback)
    to locate the company's official website and snippet.
    Returns (homepage_url, search_text_blob, excluded_reason).
    """
    query = f'"{company}" official website'
    res = _run_agent_reach(["web", "search", query, "--limit", "4"], rotator)
    if not res or not res.get("ok"):
        if client is not None:
            return _ddg_search_website(company, client)
        return None, "", None

    items = res.get("items") or []
    blob_parts = []
    candidate_url = None

    for item in items:
        url = item.get("url") or ""
        title = item.get("title") or ""
        text = item.get("text") or ""
        blob_parts.append(f"{title} {url} {text[:600]}")

        netloc = urlparse(url).netloc.lower()
        if not netloc:
            continue
        if any(agg in netloc for agg in SOCIAL_OR_AGGREGATOR_DOMAINS):
            continue

        if is_excluded_domain(netloc):
            return None, " ".join(blob_parts), f"search_domain_tld:{netloc}"

        if not candidate_url:
            parsed = urlparse(url)
            candidate_url = f"{parsed.scheme}://{parsed.netloc}"

    blob = " ".join(blob_parts)
    excl = is_excluded_country_text(blob)
    if excl:
        return None, blob, f"search_snippet:{excl}"

    return candidate_url, blob, None


def _score_email_for_person(email: str, first_name: str, last_name: str, company_domain: str) -> Tuple[int, str]:
    """Rank found emails so the exact target person's email wins over other named team emails."""
    local, dom = email.split("@", 1)
    fn = re.sub(r"[^a-z]", "", (first_name or "").lower())
    ln = re.sub(r"[^a-z]", "", (last_name or "").lower())

    score = 10
    match_type = "contact_page_named_team"

    if dom == company_domain:
        score += 30

    if fn and len(fn) >= 3 and fn in local:
        score += 40
        match_type = "contact_page_exact_person"
    if ln and len(ln) >= 3 and ln in local:
        score += 30
        match_type = "contact_page_exact_person"

    return score, match_type


def enrich_candidate(candidate: Dict, client: StealthHttpClient, rotator: ProxyRotator) -> Tuple[Optional[Dict], Optional[str]]:
    """
    Enrich one connection:
    - Find official website via agent-reach
    - Re-verify foreign status (exclude IN/PK/BD/LK)
    - Fetch homepage + contact/team/about pages via proxy-routed httpx & agent-reach web read
    - Extract real non-generic email + company context hook
    Returns (enriched_lead_dict, None) if qualified with a real email,
    or (None, skip_or_exclude_reason) otherwise.
    """
    company = candidate.get("company", "").strip()
    first = candidate.get("first_name", "").strip()
    last = candidate.get("last_name", "").strip()
    full_name = candidate.get("full_name", "").strip()

    # Fast path if CSV already had a verified personal email
    if candidate.get("csv_email"):
        dom = candidate["csv_email"].split("@", 1)[1]
        if is_excluded_domain(dom):
            return None, f"excluded:csv_email_tld:{dom}"

    # 1. Locate company website via agent-reach (with proxy-routed DDG fallback)
    time.sleep(random.uniform(1.5, 3.0))
    homepage, search_blob, excl_reason = _pick_company_website(company, rotator, client)
    if excl_reason:
        return None, f"excluded:{excl_reason}"

    if not homepage and not candidate.get("csv_email"):
        return None, "no_website_found"

    found_emails = set()
    if candidate.get("csv_email"):
        found_emails.add(candidate["csv_email"])

    context_snippets: List[str] = []
    if search_blob:
        context_snippets.append(search_blob[:400])

    company_domain = urlparse(homepage).netloc.lower().lstrip("www.") if homepage else ""

    # 2. Fetch homepage + contact/team pages via proxy-routed httpx (NO Selenium/Playwright)
    pages_to_visit: List[str] = []
    if homepage:
        pages_to_visit.append(homepage)
        for path in CONTACT_PATHS:
            pages_to_visit.append(urljoin(homepage, path))

    visited = set()
    discovered_subpages: List[str] = []

    for url in pages_to_visit[:7]:
        if url in visited:
            continue
        visited.add(url)

        resp = client.get(url)
        if not resp:
            continue

        emails, subpages, clean_text = _extract_emails_and_links_from_html(resp.text, url)

        # Verify country on live page text
        page_excl = is_excluded_country_text(clean_text[:6000])
        if page_excl:
            return None, f"excluded:website_{page_excl}"

        for e in emails:
            found_emails.add(e)
        for sp in subpages:
            if sp not in visited and sp not in discovered_subpages:
                discovered_subpages.append(sp)

        if clean_text and len(context_snippets) < 3:
            context_snippets.append(clean_text[:500])

    # Visit any discovered contact/team links from homepage nav
    for sp in discovered_subpages[:3]:
        if sp in visited:
            continue
        visited.add(sp)
        resp = client.get(sp)
        if not resp:
            continue
        emails, _, clean_text = _extract_emails_and_links_from_html(resp.text, sp)
        page_excl = is_excluded_country_text(clean_text[:6000])
        if page_excl:
            return None, f"excluded:subpage_{page_excl}"
        for e in emails:
            found_emails.add(e)

    # 3. Fallback: if no emails found via raw HTML (e.g. SPA/Next.js), use `agent-reach web read`
    if not found_emails and homepage:
        for target_url in [urljoin(homepage, "/contact"), urljoin(homepage, "/about"), homepage]:
            res = _run_agent_reach(["web", "read", target_url], rotator)
            if res and res.get("ok"):
                items = res.get("items") or []
                for it in items:
                    txt = it.get("text") or ""
                    page_excl = is_excluded_country_text(txt[:6000])
                    if page_excl:
                        return None, f"excluded:reach_read_{page_excl}"
                    for e in _extract_emails_from_text(txt):
                        found_emails.add(e)
                    if txt and len(context_snippets) < 3:
                        context_snippets.append(txt[:500])
            if found_emails:
                break

    # 4. Fallback: targeted `agent-reach web search` for the person's named email on that domain
    if not found_emails and company_domain:
        q = f'site:{company_domain} "{first}" email OR "@{company_domain}"'
        res = _run_agent_reach(["web", "search", q, "--limit", "3"], rotator)
        if res and res.get("ok"):
            for it in (res.get("items") or []):
                txt = f"{it.get('title', '')} {it.get('text', '')}"
                for e in _extract_emails_from_text(txt):
                    found_emails.add(e)

    if not found_emails:
        return None, "no_real_personal_email_found"

    # 5. Rank emails & verify MX
    ranked: List[Tuple[int, str, str]] = []
    for e in found_emails:
        dom = e.split("@", 1)[1]
        if not _has_mx_record(dom):
            continue
        sc, mtype = _score_email_for_person(e, first, last, company_domain)
        if e == candidate.get("csv_email"):
            mtype = "csv_verified"
            sc += 50
        ranked.append((sc, e, mtype))

    if not ranked:
        return None, "no_valid_mx_email"

    ranked.sort(reverse=True)
    best_score, best_email, match_type = ranked[0]

    # Build clean context summary
    raw_ctx = " ".join(context_snippets)
    clean_ctx = re.sub(r"\s+", " ", raw_ctx).strip()[:450]

    enriched = dict(candidate)
    enriched.update({
        "email": best_email,
        "all_found_emails": [r[1] for r in ranked],
        "email_match_type": match_type,
        "email_confidence_score": best_score,
        "company_website": homepage or "",
        "company_domain": company_domain,
        "company_context": clean_ctx,
    })
    return enriched, None
