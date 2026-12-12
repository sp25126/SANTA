"""Submit Wellfound applications via logged-in Playwright session (cookies: wellfound.com_cookies.txt).
Pitches pre-written in WELLFOUND_APPLICATIONS.md. 60-90s between submissions. Results: wf_applied.json.
"""
import json, pathlib, random, re, sys, time
sys.path.insert(0, '.')
from playwright.sync_api import sync_playwright

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
JOBS = [
 ("5269001", "https://wellfound.com/jobs/5269001-full-stack-web-developer",
  "I'm Saumya Patel, Ahmedabad-based, fully-remote friendly. I build end-to-end in TypeScript: React apps job seekers actually use, Node APIs, and Postgres underneath — including an enterprise assistant with auth/roles/document vaults and an email-enrichment platform with lead pipelines. Rezifi's feedback-to-builder loop (real job seekers using the resume editor daily) is the kind of product I want to work on. Portfolio: webrox.xyz · GitHub: github.com/sp25126 · Demo: https://youtu.be/aZr25Oo_l4o"),
 ("4897619", "https://wellfound.com/jobs/4897619-full-stack-developer-ai-saas",
  "I'm Saumya Patel. My recent work is exactly ownership-shaped: live products (stage.entrext.com), an email-enrichment SaaS-style platform, an AI interviewing agent, and an ERP-style assistant — React/Next.js/TypeScript frontends, Node REST APIs with auth, and AI-powered workflows (LLM APIs, n8n, RAG) inside them. Shipping whole features — dashboard to API to deployment — is my normal. webrox.xyz · github.com/sp25126"),
 ("5240770", "https://wellfound.com/jobs/5240770-full-stack-ai-engineer",
  "I'm Saumya Patel, Ahmedabad (remote India). I build production AI software: multi-step LLM agent flows, RAG over documents (Qdrant), scoring logic checked against sample data, and the React/Node product surface around them — e.g. an AI interviewer that scores candidates from resumes/GitHub and an enterprise assistant with vaults and clearance workflows. Turning AI-tool prototypes into real, trustable software is literally my last six months. Snowflake specifics I'd ramp on; agent/product engineering is home turf. webrox.xyz · github.com/sp25126"),
 ("5149747", "https://wellfound.com/jobs/5149747-react-frontend-developer",
  "I'm Saumya Patel. React + TypeScript component architecture is my strongest suit: a live review/collaboration platform (stage.entrext.com), Shopify storefronts for clients, and polished UIs for several full-stack AI products. My formal years are under the 2-5 asked, but shipped, used-by-real-people React is what I have instead — happy to prove it on a small task. webrox.xyz · github.com/sp25126"),
 ("4101394", "https://wellfound.com/jobs/4101394-full-stack-ai-engineer-intern",
  "I'm Saumya Patel. AI agent-led workflow automation is my niche: enrichment pipelines, multi-step agent flows, connectors/APIs between tools (n8n orchestration), with React/TypeScript on the front and Node APIs behind. Intern-sized scope is fine — I learn fastest shipping real features in a workflow platform like yours. webrox.xyz · demo: https://youtu.be/aZr25Oo_l4o"),
]

def load_cookies():
    out = []
    for line in pathlib.Path("wellfound.com_cookies.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip(): continue
        f = line.split("\t")
        if len(f) >= 7:
            out.append({"name": f[5], "value": f[6], "domain": f[0].lstrip(".") or "wellfound.com",
                        "path": f[2] or "/", "secure": f[3].upper() == "TRUE", "httpOnly": False,
                        "expires": int(f[4]) if f[4].isdigit() else -1})
    return out

def apply_one(page, jid, url, pitch):
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    body = page.locator("body").inner_text(timeout=15000)
    if re.search(r"\bApplied\b", body) and not re.search(r"Apply now", body):
        return "already_applied?"
    page.locator("text=/Apply now/i").first.click(timeout=10000)
    page.wait_for_timeout(2500)
    ta = page.locator("textarea").last
    ta.click(timeout=10000); ta.fill(pitch)
    page.get_by_role("button", name=re.compile(r"send application", re.I)).click(timeout=10000)
    page.wait_for_timeout(5000)
    after = page.locator("body").inner_text(timeout=15000)
    ok = bool(re.search(r"application sent|you applied|applied successfully|Application submitted", after, re.I)) \
        or ("Applied" in after and "Apply now" not in after)
    return "submitted" if ok else "unknown:" + after[-300:].replace("\n", " ")

def main():
    results = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA)
        ctx.add_cookies(load_cookies())
        page = ctx.new_page()
        for i, (jid, url, pitch) in enumerate(JOBS):
            try:
                status = apply_one(page, jid, url, pitch)
            except Exception as e:
                status = f"error: {str(e)[:200]}"
            print(jid, status, flush=True)
            results.append({"id": jid, "url": url, "status": status})
            pathlib.Path("wf_applied.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
            if i < len(JOBS) - 1:
                d = random.uniform(60, 90); print(f"waiting {d:.1f}s...", flush=True); time.sleep(d)
        b.close()
    print(json.dumps(results, indent=1))

if __name__ == "__main__":
    main()
