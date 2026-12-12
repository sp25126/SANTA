"""
Top 1% curiosity-driven email writer tailored to Saumya Patel's resume,
targeting foreign agencies, 1st-degree referrers, and HR/talent leads.
"""

import html
import json
import random
from typing import Dict, List

from config import CANDIDATE_PROFILE, EMAIL_DRAFTS_HTML, EMAIL_DRAFTS_JSON


def _pick_relevant_proof(lead: Dict) -> str:
    """Select the sharpest, most relevant real project from Saumya's resume."""
    haystack = f"{lead.get('company', '')} {lead.get('position', '')} {lead.get('company_context', '')}".lower()

    if any(k in haystack for k in ("shopify", "ecommerce", "e-commerce", "storefront", "dtc", "retail")):
        return (
            f"I recently shipped custom Shopify storefronts & landing pages at TheClearFortress, "
            f"plus STAGE ({CANDIDATE_PROFILE['stage_url']}), a live website UI-feedback and dev-handoff SaaS."
        )
    if any(k in haystack for k in ("lead", "outreach", "marketing", "growth", "crm", "automation", "n8n")):
        return (
            f"I built Neuromail (enrichment & lead-intelligence automation: {CANDIDATE_PROFILE['demos']['neuromail']}) "
            f"and STAGE ({CANDIDATE_PROFILE['stage_url']}), a live website review platform."
        )
    if lead.get("category") == "hr" or any(k in haystack for k in ("recruit", "hiring", "talent", "hr", "people")):
        return (
            f"I built FAB (an AI interviewing agent that scores resumes + GitHub profiles: "
            f"{CANDIDATE_PROFILE['demos']['fab']}) and STAGE ({CANDIDATE_PROFILE['stage_url']})."
        )
    return (
        f"I built STAGE ({CANDIDATE_PROFILE['stage_url']}), a live website review & dev-handoff SaaS, "
        f"and Synapulse AI (an enterprise ERP + AI assistant with role-based clearance)."
    )


def _agency_email(lead: Dict) -> Dict[str, str]:
    conn_name = lead.get("full_name") or "your team"
    conn_pos = lead.get("position") or "team member"
    company = lead.get("company") or "your studio"
    proof = _pick_relevant_proof(lead)

    subjects = [
        f"Connected with {conn_name} on LinkedIn — AI-IDE full-stack builder for {company}",
        f"{company} — referred via LinkedIn connection ({conn_name})",
        f"Part-time / contract AI-IDE full-stack developer for {company}",
    ]
    subject = random.choice(subjects)

    body = f"""Hi {company} Hiring Team,

I (Saumya Patel) am connected to {conn_name} ({conn_pos}) on LinkedIn, and I'm reaching out directly to your careers team.

I'm transparent about how I build: I am completely dependent on AI IDEs to make full-stack web apps (React, Next.js, TypeScript, Node.js, Three.js, Shopify, and n8n/RAG workflows), which lets me ship production prototypes fast. {proof}

I'm looking for a remote part-time (preferred), contract, freelance, or full-time role.

Portfolio / CV: {CANDIDATE_PROFILE['portfolio']}
GitHub: {CANDIDATE_PROFILE['github']}
Live Product: {CANDIDATE_PROFILE['stage_url']}

If you like my CV and think I could work with {company}, let's discuss in an interview.

Best,
{CANDIDATE_PROFILE['name']}"""

    return {"subject": subject, "body": body}


def _referrer_email(lead: Dict) -> Dict[str, str]:
    conn_name = lead.get("full_name") or "your colleague"
    conn_pos = lead.get("position") or "team member"
    company = lead.get("company") or "your team"
    proof = _pick_relevant_proof(lead)

    subjects = [
        f"Connected with {conn_name} on LinkedIn — AI-IDE full-stack builder for {company}",
        f"{company} careers — connected with {conn_name} on LinkedIn",
    ]
    subject = random.choice(subjects)

    body = f"""Hi {company} Team,

I (Saumya Patel) am connected to {conn_name} ({conn_pos}) on LinkedIn, and wanted to share my profile directly.

I am completely dependent on AI IDEs to make full-stack web apps (React, Next.js, TypeScript, Node.js, Three.js, n8n/RAG). {proof}

I'm looking for a remote part-time (preferred), contract, freelance, or full-time role.

Portfolio / CV: {CANDIDATE_PROFILE['portfolio']}
GitHub: {CANDIDATE_PROFILE['github']}

If you like my CV and think I could work with {company}, let's discuss in an interview.

Best,
{CANDIDATE_PROFILE['name']}"""

    return {"subject": subject, "body": body}


def _hr_email(lead: Dict) -> Dict[str, str]:
    conn_name = lead.get("full_name") or "your colleague"
    conn_pos = lead.get("position") or "team member"
    company = lead.get("company") or "your team"
    proof = _pick_relevant_proof(lead)

    subjects = [
        f"Connected with {conn_name} on LinkedIn — AI-IDE full-stack role at {company}",
        f"{company} Careers — Saumya Patel (AI-IDE full-stack builder)",
    ]
    subject = random.choice(subjects)

    body = f"""Hi {company} Hiring Team,

I (Saumya Patel) am connected to {conn_name} ({conn_pos}) on LinkedIn, and I'm reaching out directly to your careers team.

I am completely dependent on AI IDEs to make full-stack web apps (React, Next.js, TypeScript, Node.js, Three.js, n8n/RAG), using AI-assisted workflows to ship fast. {proof}

I'm open to remote part-time (preferred), contract, freelance, or full-time opportunities.

Portfolio / CV: {CANDIDATE_PROFILE['portfolio']}
GitHub: {CANDIDATE_PROFILE['github']}
Live Product: {CANDIDATE_PROFILE['stage_url']}

If you like my CV and think I could work with {company}, let's discuss in an interview.

Best,
{CANDIDATE_PROFILE['name']}"""

    return {"subject": subject, "body": body}


def generate_drafts(leads: List[Dict]) -> List[Dict]:
    """Generate personalized drafts for all qualified leads and save JSON + HTML preview."""
    drafts: List[Dict] = []
    for lead in leads:
        cat = lead.get("category", "agency")
        if cat == "hr":
            msg = _hr_email(lead)
        elif cat == "referrer":
            msg = _referrer_email(lead)
        else:
            msg = _agency_email(lead)

        drafts.append({
            "to_email": lead["email"],
            "to_name": lead.get("full_name", ""),
            "company": lead.get("company", ""),
            "position": lead.get("position", ""),
            "category": cat,
            "email_match_type": lead.get("email_match_type", ""),
            "company_website": lead.get("company_website", ""),
            "subject": msg["subject"],
            "body": msg["body"],
        })

    with open(EMAIL_DRAFTS_JSON, "w", encoding="utf-8") as f:
        json.dump(drafts, f, indent=2, ensure_ascii=False)

    _render_html_preview(drafts)
    return drafts


def _render_html_preview(drafts: List[Dict]) -> None:
    cards = []
    for i, d in enumerate(drafts, 1):
        cards.append(f"""
        <div class="card">
          <div class="meta">
            <span class="badge {html.escape(d['category'])}">{html.escape(d['category'].upper())}</span>
            <span class="match">{html.escape(d['email_match_type'])}</span>
            <strong>#{i} {html.escape(d['to_name'])}</strong> &lt;{html.escape(d['to_email'])}&gt;
            — {html.escape(d['company'])} ({html.escape(d['position'])})
          </div>
          <div class="subject">Subject: {html.escape(d['subject'])}</div>
          <pre class="body">{html.escape(d['body'])}</pre>
        </div>
        """)

    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Email Drafts Preview ({len(drafts)})</title>
  <style>
    body {{ font-family: system-ui, -apple-system, sans-serif; background: #0f1115; color: #e6e8ee; margin: 0; padding: 24px; }}
    h1 {{ font-size: 20px; margin-bottom: 16px; }}
    .card {{ background: #181b22; border: 1px solid #2a2f3a; border-radius: 10px; padding: 16px; margin-bottom: 16px; }}
    .meta {{ font-size: 13px; color: #9aa4b2; margin-bottom: 8px; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; margin-right: 6px; }}
    .badge.agency {{ background: #1d4ed8; color: #fff; }}
    .badge.referrer {{ background: #047857; color: #fff; }}
    .badge.hr {{ background: #7c3aed; color: #fff; }}
    .match {{ background: #262b36; padding: 2px 6px; border-radius: 4px; font-size: 11px; margin-right: 8px; }}
    .subject {{ font-weight: 600; color: #fff; margin-bottom: 10px; }}
    .body {{ white-space: pre-wrap; font-family: inherit; font-size: 14px; line-height: 1.5; margin: 0; color: #d5dae2; }}
  </style>
</head>
<body>
  <h1>Email Drafts Preview ({len(drafts)} qualified foreign leads)</h1>
  {''.join(cards) if cards else '<p>No drafts generated yet.</p>'}
</body>
</html>"""

    with open(EMAIL_DRAFTS_HTML, "w", encoding="utf-8") as f:
        f.write(page)
