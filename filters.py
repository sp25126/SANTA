"""
CSV parsing, strict country exclusion (India, Pakistan, Bangladesh, Sri Lanka),
generic-email rejection, and target categorization (agency / hr / referrer).
"""

import csv
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from config import (
    AGENCY_KEYWORDS,
    CONNECTIONS_CSV,
    EXCLUDED_COUNTRY_KEYWORDS,
    EXCLUDED_PHONE_PREFIXES,
    EXCLUDED_TLDS,
    GENERIC_EMAIL_PREFIXES,
    HR_KEYWORDS,
    IGNORED_EMAIL_DOMAINS,
    REFERRER_KEYWORDS,
)

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


def is_excluded_domain(domain_or_url: str) -> bool:
    """Return True if domain/URL belongs to an excluded country TLD (.in, .pk, .bd, .lk)."""
    if not domain_or_url:
        return False
    val = domain_or_url.strip().lower()
    if "://" in val:
        val = urlparse(val).netloc.lower()
    val = val.split(":")[0].strip(".")
    return any(val.endswith(tld) for tld in EXCLUDED_TLDS)


def is_excluded_country_text(text: str) -> Optional[str]:
    """
    Check if text contains strong signals of India, Pakistan, Bangladesh, or Sri Lanka.
    Returns the matched signal string if excluded, else None.
    """
    if not text:
        return None
    lowered = text.lower()

    # Check phone prefixes
    for prefix in EXCLUDED_PHONE_PREFIXES:
        if prefix in lowered:
            return f"phone:{prefix}"

    # Check word-boundary country/city/state keywords
    for kw in EXCLUDED_COUNTRY_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", lowered):
            return f"keyword:{kw}"

    # Check Indian/Pakistani/Bangladeshi/Sri Lankan domain mentions in company names (e.g. MintAI.in)
    for tld in EXCLUDED_TLDS:
        if re.search(rf"[a-z0-9]{re.escape(tld)}\b", lowered):
            return f"tld:{tld}"

    return None


def is_valid_personal_email(email: str) -> bool:
    """
    Strictly reject generic/role-based emails (info@, hello@, hr@, careers@, etc.)
    and disposable/platform/asset domains.
    """
    if not email:
        return False
    email = email.strip().lower()
    if not EMAIL_REGEX.match(email):
        return False

    local, domain = email.split("@", 1)

    if is_excluded_domain(domain):
        return False

    if domain in IGNORED_EMAIL_DOMAINS:
        return False

    # Reject asset extensions mistakenly matched
    if domain.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
        return False

    # Reject exact or prefix+digits generic local parts (e.g. info, info1, hr, contact)
    clean_local = re.sub(r"[0-9._-]+$", "", local)
    if local in GENERIC_EMAIL_PREFIXES or clean_local in GENERIC_EMAIL_PREFIXES:
        return False

    return True


def categorize_contact(company: str, position: str) -> Tuple[Optional[str], int]:
    """
    Classify a connection into ('agency' | 'hr' | 'referrer') and assign a priority score.
    Returns (None, 0) if the contact has neither company nor relevant role.
    """
    comp_l = (company or "").lower()
    pos_l = (position or "").lower()

    if not comp_l and not pos_l:
        return None, 0

    # Skip obvious non-target roles like students or retired unless at an agency
    if any(skip in pos_l for skip in ("student", "intern", "trainee", "aspiring", "looking for")):
        if not any(k in comp_l for k in AGENCY_KEYWORDS):
            return None, 0

    is_hr = any(re.search(rf"\b{re.escape(k)}\b", pos_l) for k in HR_KEYWORDS)
    is_agency_comp = any(re.search(rf"\b{re.escape(k)}\b", comp_l) for k in AGENCY_KEYWORDS)
    is_agency_pos = any(re.search(rf"\b{re.escape(k)}\b", pos_l) for k in ("agency", "studio", "shopify", "web developer", "ai"))
    is_referrer = any(re.search(rf"\b{re.escape(k)}\b", pos_l) for k in REFERRER_KEYWORDS)

    score = 0
    if is_hr:
        category = "hr"
        score += 70
        if is_agency_comp:
            score += 20
    elif is_agency_comp or is_agency_pos:
        category = "agency"
        score += 65
        if any(k in pos_l for k in ("founder", "co-founder", "ceo", "cto", "partner", "director", "owner")):
            score += 25
        if any(k in comp_l + " " + pos_l for k in ("ai", "shopify", "automation", "product", "studio", "next", "react")):
            score += 15
    elif is_referrer and comp_l and comp_l not in ("self employed", "self-employed", "freelance", "freelancer"):
        category = "referrer"
        score += 55
        if any(k in pos_l for k in ("cto", "lead", "head", "vp", "principal", "staff", "ai", "product")):
            score += 20
    else:
        return None, 0

    return category, score


def load_and_prefilter_connections(csv_path: Path = CONNECTIONS_CSV) -> Tuple[List[Dict], List[Dict]]:
    """
    Load LinkedIn Connections.csv, exclude IN/PK/BD/LK rows before counting,
    and return (candidates, excluded_rows).
    """
    candidates: List[Dict] = []
    excluded: List[Dict] = []

    with open(csv_path, "r", encoding="utf-8-sig", errors="replace") as f:
        # Skip LinkedIn export preamble until header row
        header_found = False
        for line in f:
            if line.startswith("First Name,Last Name"):
                header_found = True
                break
        if not header_found:
            f.seek(0)

        # Re-read using DictReader from the header line
        f.seek(0)
        lines = f.readlines()

    header_idx = 0
    for idx, line in enumerate(lines):
        if line.startswith("First Name,Last Name"):
            header_idx = idx
            break

    reader = csv.DictReader(lines[header_idx:])
    for row in reader:
        first = (row.get("First Name") or "").strip()
        last = (row.get("Last Name") or "").strip()
        url = (row.get("URL") or "").strip()
        email = (row.get("Email Address") or "").strip()
        company = (row.get("Company") or "").strip()
        position = (row.get("Position") or "").strip()
        connected_on = (row.get("Connected On") or "").strip()

        if not first and not last:
            continue

        # 1. Country exclusion check on CSV fields
        combined_text = f"{company} | {position} | {email}"
        excl_reason = is_excluded_country_text(combined_text)
        if not excl_reason and email and "@" in email:
            if is_excluded_domain(email.split("@", 1)[1]):
                excl_reason = f"email_tld:{email.split('@', 1)[1]}"

        if excl_reason:
            excluded.append({
                "name": f"{first} {last}".strip(),
                "company": company,
                "position": position,
                "reason": f"csv_prefilter:{excl_reason}",
            })
            continue

        # 2. Categorize
        category, score = categorize_contact(company, position)
        if not category:
            continue

        # Boost if CSV already has a valid personal email
        valid_csv_email = email if is_valid_personal_email(email) else ""
        if valid_csv_email:
            score += 30

        candidates.append({
            "first_name": first,
            "last_name": last,
            "full_name": f"{first} {last}".strip(),
            "linkedin_url": url,
            "csv_email": valid_csv_email,
            "company": company,
            "position": position,
            "connected_on": connected_on,
            "category": category,
            "priority_score": score,
        })

    # Sort highest priority first
    candidates.sort(key=lambda x: x["priority_score"], reverse=True)
    return candidates, excluded
