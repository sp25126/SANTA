"""Fetch GradSPro feed via /api/posts.php (cookie in gradspro.com_cookies.txt),
score posts against Saumya's resume skills, write gradspro_jobs.json/.csv + SHORTLIST.md.
Usage: python gradspro_jobs.py [max_per_query]
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from html.parser import HTMLParser
from pathlib import Path

BASE = Path(__file__).resolve().parent
SITE = "https://gradspro.com"
COOKIE_TXT = BASE / "gradspro.com_cookies.txt"
MAX_PER_QUERY = int(sys.argv[1]) if len(sys.argv) > 1 else 400

# Resume-derived target terms (Saumya_Patel_Resume (2).pdf): AI product dev,
# React/Next.js/TS frontend, Shopify, n8n/RAG/LLM automation, Three.js, prototyping.
QUERIES = ["AI", "React", "Next.js", "Frontend", "Shopify", "n8n", "Automation",
           "LLM", "Prompt", "Full Stack", "Fullstack", "Three.js", "WebGL",
           "TypeScript", "Node.js", "RAG", "Product Developer", "Web Developer",
           "AI Engineer", "Software Developer", "Vibe Coder", "Landing Page", "Remote"]
CUTOFF = "2026-12-05"  # last 7 days only (today 2026-12-12)

def cookie_header():
    parts = []
    for line in COOKIE_TXT.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        f = line.split("\t")
        if len(f) >= 7:
            parts.append(f"{f[5]}={f[6]}")
    return "; ".join(parts)

def fetch_posts(q, last_id=0, limit=10):
    qs = urllib.parse.urlencode({"last_id": last_id, "limit": limit, "q": q})
    req = urllib.request.Request(f"{SITE}/api/posts.php?{qs}", headers={
        "Cookie": cookie_header(), "Accept": "application/json",
        "User-Agent": "Mozilla/5.0", "Referer": f"{SITE}/feed"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

class CardParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.jobs, self.cur = [], None
        self.capture = None  # 'title'|'loc'|'exp'|'body'|'date'
        self.depth_body = 0
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        if tag == "article" and "job-card" in cls:
            self.cur = {"id": int(a.get("data-post", 0)), "title": "", "location": "",
                        "experience": "", "date": "", "body": "", "emails": set(), "links": set()}
        if self.cur is None: return
        if a.get("data-email"): self.cur["emails"].add(a["data-email"])
        if tag == "a" and a.get("href", "").startswith("http") and "gradspro.com" not in a["href"]:
            self.cur["links"].add(a["href"])
        if tag == "h3" and "job-card__title" in cls: self.capture = "title"
        elif "tag--loc" in cls: self.capture = "loc"
        elif "tag--exp" in cls: self.capture = "exp"
        elif tag == "time": self.capture = "date"; self.cur["date"] = a.get("datetime", "")
        elif "job-card__body" in cls: self.capture = "body"; self.depth_body = 1
        elif self.capture == "body": self.depth_body += 1
        if tag == "br" and self.capture == "body": self.cur["body"] += "\n"
    def handle_endtag(self, tag):
        if self.cur is None: return
        if self.capture == "body":
            self.depth_body -= 1
            if self.depth_body <= 0: self.capture = None
        elif tag in ("h3", "span", "time") and self.capture in ("title", "loc", "exp", "date"):
            self.capture = None
        if tag == "article":
            for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", self.cur["body"]):
                self.cur["emails"].add(e.lower())
            self.cur["emails"], self.cur["links"] = sorted(self.cur["emails"]), sorted(self.cur["links"])
            self.cur["body"] = re.sub(r"\n{3,}", "\n\n", self.cur["body"]).strip()
            self.jobs.append(self.cur); self.cur = None
    def handle_data(self, data):
        if self.cur is not None and self.capture:
            self.cur[{"title": "title", "loc": "location", "exp": "experience",
                      "body": "body", "date": "date"}[self.capture]] += data

STRONG = {  # weight = resume fit
    "ai product": 5, "product developer": 5, "ai-native": 5, "rapid prototyping": 5,
    "n8n": 5, "rag": 5, "llm": 4, "prompt engineer": 4, "prompting": 3,
    "react": 4, "next.js": 4, "nextjs": 4, "typescript": 4, "shopify": 4,
    "three.js": 4, "webgl": 3, "frontend": 3, "front-end": 3, "full-stack": 3, "fullstack": 3,
    "node.js": 3, "node": 2, "ai automation": 5, "automation": 2, "ai engineer": 4,
    "ai developer": 4, "generative ai": 4, "genai": 3, "landing page": 3,
    "web developer": 2, "software developer": 2, "product engineer": 4, "vibe coder": 3,
    "qdrant": 3, "api integration": 2, "prototyp": 3, "intern": 2,
}
NEGATIVE = ["sap abap", "sales", "marketing executive", "business development executive",
            "hr executive", "human resource", "telecaller", "content writer", "accountant",
            "laravel", "php developer", ".net developer", "java developer", "mainframe"]
SENIOR_RE = re.compile(r"(\d+)\s*[-–+]?\s*(?:to\s*\d+\s*)?(?:yrs|years)")
def score(job):
    text = f"{job['title']} {job['body']} {job['experience']}".lower()
    s, why = 0, []
    for k, w in STRONG.items():
        if k in text: s += w; why.append(k)
    for n in NEGATIVE:
        if n in text and n not in ("sales",): s -= 4; why.append(f"neg:{n}")
    m = SENIOR_RE.findall(text)
    yrs = 0
    for small in re.finditer(r"(\d+)\s*[-–]\s*(\d+)\s*(?:yrs|years)", text):
        yrs = max(yrs, int(small.group(1)))
    for small in re.finditer(r"(\d+)\+\s*(?:yrs|years)", text):
        yrs = max(yrs, int(small.group(1)))
    exp = job["experience"].lower()
    if any(k in exp for k in ("fresher", "0-", "intern")): s += 3; why.append("entry-exp")
    elif yrs >= 5: s -= 8; why.append(f"needs-{yrs}yrs")
    elif yrs >= 3: s -= 3; why.append(f"needs-{yrs}yrs")
    loc = job["location"].lower()
    if "remote" in loc or "ahmedabad" in loc or "gandhinagar" in loc: s += 2; why.append("loc:remote/local")
    elif "india" in loc: s += 1
    return s, sorted(set(why)), yrs

def main():
    seen, matched = {}, {}  # id -> job, id -> queries
    for q in QUERIES:
        last_id, n = 0, 0
        while n < MAX_PER_QUERY:
            d = fetch_posts(q, last_id)
            if not d.get("ok") or not d.get("posts"): break
            p = CardParser(); p.feed("".join(d["posts"])); p.close()
            for j in p.jobs:
                seen[j["id"]] = j; matched.setdefault(j["id"], set()).add(q)
            n += len(p.jobs); last_id = d.get("last_id", last_id)
            if not d.get("has_more") or not p.jobs: break
            time.sleep(0.15)
        print(f"q={q!r}: cumulative={len(seen)}", file=sys.stderr)
    jobs = []
    for jid, j in seen.items():
        if (j.get("date") or "")[:10] < CUTOFF:
            continue  # 7-day window only
        s, why, yrs = score(j)
        remote = "remote" in f"{j['location']} {j['body'][:800]}".lower() or "work from home" in j["body"].lower()
        jobs.append({**j, "id": jid, "score": s, "remote": remote, "matched_on": why, "queries": sorted(matched[jid]),
                     "min_years_mentioned": yrs, "apply_url": j["links"][0] if j["links"] else f"{SITE}/feed",
                     "url": f"{SITE}/feed#post-{jid}"})
    jobs.sort(key=lambda x: (not x["remote"], -x["score"], -x["id"]))  # remote preferred
    (BASE / "gradspro_jobs.json").write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    with open(BASE / "gradspro_jobs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["remote", "score", "id", "date", "title", "location", "experience", "emails", "apply_link", "matched_on"])
        for j in jobs:
            w.writerow([j["remote"], j["score"], j["id"], j["date"], j["title"], j["location"], j["experience"],
                        ";".join(j["emails"]), j["apply_url"], ",".join(j["matched_on"])])
    top = [j for j in jobs if j["score"] >= 6][:30]
    md = ["# GradSPro shortlist — last 7 days (from 2026-12-05), remote-first, scored vs Saumya's resume", "",
          f"Fetched {len(seen)} unique posts across {len(QUERIES)} queries; {len(jobs)} in 7-day window. Top {len(top)} (score>=6, remote first):", ""]
    for j in top:
        md += [f"## [{j['score']}] {j['title']}  (post {j['id']}, {j['date'][:10]})",
               f"- Location/Exp: {j['location'] or '-'} · {j['experience'] or '-'}",
               f"- Why: {', '.join(j['matched_on'])}",
               f"- Apply/email: {'; '.join(j['emails']) or j['apply_url']}",
               f"- Feed: {j['url']}", "", "> " + j["body"].replace("\n", " ")[:600], ""]
    (BASE / "SHORTLIST.md").write_text("\n".join(md), encoding="utf-8")
    print(f"total={len(jobs)} shortlist={len(top)} top_score={jobs[0]['score'] if jobs else 0}")

if __name__ == "__main__":
    main()
