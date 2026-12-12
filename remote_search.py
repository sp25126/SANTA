"""Remote-only GradSPro search, 30-day window, scored vs resume. Reuses gradspro_jobs helpers.
Excludes posts already applied to (by post id). Writes remote_jobs.json/.csv + REMOTE_SHORTLIST.md.
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, '.')
from gradspro_jobs import CardParser, cookie_header, score, SITE

CUTOFF = "2026-11-12"  # 30 days before 2026-12-12
APPLIED_IDS = {1119, 876, 1121, 904, 1008, 994, 1043, 1069, 698, 747, 387, 257}
QUERIES = ["Remote", "WFH", "Work From Home"]

def fetch(params):
    qs = urllib.parse.urlencode(params)
    req = urllib.request.Request(f"{SITE}/api/posts.php?{qs}", headers={
        "Cookie": cookie_header(), "Accept": "application/json",
        "User-Agent": "Mozilla/5.0", "Referer": f"{SITE}/feed"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def collect(label, extra, cap=800):
    seen, last_id, n = {}, 0, 0
    while n < cap:
        d = fetch({"last_id": last_id, "limit": 10, **extra})
        if not d.get("ok") or not d.get("posts"): break
        p = CardParser(); p.feed("".join(d["posts"])); p.close()
        for j in p.jobs: seen[j["id"]] = j
        n += len(p.jobs); last_id = d.get("last_id", last_id)
        if not d.get("has_more") or not p.jobs: break
        time.sleep(0.15)
    print(f"{label}: {len(seen)}", file=sys.stderr)
    return seen

def is_remote(j):
    t = f"{j['location']} {j['body'][:1200]}".lower()
    return ("remote" in t or "work from home" in t or "wfh" in t
            or "work-from-home" in t or "100% remote" in t)

def main():
    pool = {}
    for q in QUERIES:
        pool.update(collect(f"q={q}", {"q": q}))
    pool.update(collect("loc=Remote", {"loc": "Remote"}))
    jobs = []
    for jid, j in pool.items():
        if jid in APPLIED_IDS or (j.get("date") or "")[:10] < CUTOFF or not is_remote(j):
            continue
        s, why, yrs = score(j)
        clean_emails = sorted({e[:-4] if e.endswith("read") and "@" in e[:-4] else e for e in j["emails"]})
        jobs.append({**j, "id": jid, "score": s, "matched_on": why, "min_years_mentioned": yrs,
                     "emails": clean_emails,
                     "apply_url": j["links"][0] if j["links"] else f"{SITE}/feed",
                     "url": f"{SITE}/feed#post-{jid}"})
    jobs.sort(key=lambda x: (-x["score"], -x["id"]))
    Path("remote_jobs.json").write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    with open("remote_jobs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["score", "id", "date", "title", "location", "experience", "emails", "apply_link", "matched_on"])
        for j in jobs:
            w.writerow([j["score"], j["id"], j["date"], j["title"], j["location"], j["experience"],
                        ";".join(j["emails"]), j["apply_url"], ",".join(j["matched_on"])])
    top = [j for j in jobs if j["score"] >= 6]
    md = [f"# Remote GradSPro shortlist - 30 days (from {CUTOFF}), scored vs resume", "",
          f"Pool fetched: {len(pool)} unique. Remote + in-window + not already applied: {len(jobs)}. Score>=6: {len(top)}.", ""]
    for j in top:
        md += [f"## [{j['score']}] {j['title']} (post {j['id']}, {j['date'][:10]})",
               f"- {j['location'] or '-'} · {j['experience'] or '-'} · Why: {', '.join(j['matched_on'])}",
               f"- Apply: {'; '.join(j['emails']) or j['apply_url']} · Feed: {j['url']}", "",
               "> " + j["body"].replace("\n", " ")[:500], ""]
    Path("REMOTE_SHORTLIST.md").write_text("\n".join(md), encoding="utf-8")
    print(f"pool={len(pool)} remote30d={len(jobs)} score>=6={len(top)}")

if __name__ == "__main__":
    main()
