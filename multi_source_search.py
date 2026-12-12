"""Multi-source public remote-job sweep (no login): Remotive API, RemoteOK API, Himalayas API.
Scores vs Saumya's resume (gradspro_jobs.STRONG). Writes multi_jobs.json/.csv + MULTI_SHORTLIST.md.
Remaining sites (BuiltIn/YC/Contra/Hirist/foundit/Naukri/Vibehackers/Upwork) handled via agent-reach web search.
"""
import csv, json, re, sys, time, urllib.parse, urllib.request
from html import unescape
from pathlib import Path
sys.path.insert(0, '.')
from gradspro_jobs import STRONG

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
QUERIES = ["frontend developer", "full stack developer", "react developer", "AI engineer", "typescript developer"]
SENIOR = ("senior", "staff", "principal", "lead ", "head of", "director", "vp ", "architect")

def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)

def clean(s):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def score(text, title=""):
    t = text.lower(); s, why = 0, []
    for k, w in STRONG.items():
        if k in t: s += w; why.append(k)
    if any(w in title.lower() for w in SENIOR): s -= 6; why.append("senior-title")
    return s, sorted(set(why))

def emails_in(text):
    return sorted(set(e.lower() for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text or "")))

def remotive():
    out = {}
    for q in QUERIES:
        qs = urllib.parse.urlencode({"search": q, "category": "software-development", "limit": 50})
        try:
            for j in get_json(f"https://remotive.com/api/remote-jobs?{qs}").get("jobs", []):
                loc = (j.get("candidate_required_location") or "")
                out[j["id"]] = {"source": "Remotive", "title": j.get("title", ""), "company": j.get("company_name", ""),
                                "url": j.get("url", ""), "apply_url": j.get("apply_url") or j.get("url", ""),
                                "location": loc, "posted": (j.get("pub_date") or "")[:10],
                                "description": clean(j.get("description")), "tags": j.get("tags", [])}
        except Exception as e: print(f"remotive {q} failed {e}", file=sys.stderr)
        time.sleep(1)
    return out

def remoteok():
    out = {}
    try:
        data = get_json("https://remoteok.com/api")
        for j in data:
            if not isinstance(j, dict) or not j.get("id"): continue
            title = j.get("position", "")
            out[f"rok-{j['id']}"] = {"source": "RemoteOK", "title": title, "company": j.get("company", ""),
                                    "url": f"https://remoteok.com/remote-jobs/{j.get('slug','')}", "apply_url": f"https://remoteok.com/remote-jobs/{j.get('slug','')}",
                                    "location": j.get("location", ""), "posted": (j.get("date") or "")[:10],
                                    "description": clean(j.get("description")), "tags": j.get("tags", [])}
    except Exception as e: print(f"remoteok failed {e}", file=sys.stderr)
    return out

def himalayas():
    out = {}
    for q in QUERIES:
        for page in (1, 2):
            qs = urllib.parse.urlencode({"q": q, "page": page})
            try:
                for j in get_json(f"https://himalayas.app/jobs/api/search?{qs}").get("jobs", []):
                    slug = j.get("slug") or j.get("applicationLink") or ""
                    url = f"https://himalayas.app/jobs/{slug}" if j.get("slug") else (j.get("applicationLink") or "")
                    locs = [l.get("name", str(l)) if isinstance(l, dict) else str(l) for l in (j.get("locationRestrictions") or [])]
                    comp = j.get("companyName") or (j.get("company", {}).get("name", "") if isinstance(j.get("company"), dict) else (j.get("company") or ""))
                    out[j.get("id") or url] = {"source": "Himalayas", "title": j.get("title", ""),
                        "company": comp,
                        "url": url, "apply_url": j.get("applicationLink") or url,
                        "location": ", ".join(locs), "posted": (j.get("createdAt") or "")[:10],
                        "description": clean(j.get("excerpt") or j.get("description")), "tags": j.get("skills") or j.get("tags") or []}
            except Exception as e: print(f"himalayas {q} p{page} failed {e}", file=sys.stderr)
            time.sleep(1)
    return out

def main():
    pool = {}
    for name, fn in [("Remotive", remotive), ("RemoteOK", remoteok), ("Himalayas", himalayas)]:
        got = fn(); pool.update(got); print(f"{name}: {len(got)} (cumulative {len(pool)})", file=sys.stderr)
    def india_ok(loc):
        t = (loc or "").lower()
        if any(x in t for x in ("india", "worldwide", "global", "anywhere", "apac", "asia")): return True
        if "only" in t or "us " in t[:12] or t.startswith(("usa", "canada", "europe", "eu")): return False
        return t in ("", "remote")  # unspecified remote usually worldwide
    jobs = []
    for j in pool.values():
        if not india_ok(j["location"]): continue
        if any(w in j["title"].lower() for w in SENIOR): continue
        s, why = score(f"{j['title']} {j['description']} {' '.join(map(str, j['tags']))}", j["title"])
        jobs.append({**j, "score": s, "matched_on": why, "emails": emails_in(j["description"])})
    jobs.sort(key=lambda x: -x["score"])
    Path("multi_jobs.json").write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    with open("multi_jobs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["source", "score", "posted", "title", "company", "location", "emails", "apply_url"])
        for j in jobs: w.writerow([j["source"], j["score"], j["posted"], j["title"], j["company"], j["location"], ";".join(j["emails"]), j["apply_url"]])
    top = [j for j in jobs if j["score"] >= 8][:25]
    md = ["# Multi-source remote shortlist (Remotive/RemoteOK/Himalayas APIs)", "",
          f"Pool: {len(pool)}. Score>=8 shown ({len(top)}), full list in multi_jobs.json/csv.", ""]
    for j in top:
        md += [f"## [{j['score']}] {j['title']} — {j['company']} ({j['source']}, {j['posted']})",
               f"- Location: {j['location'] or '-'} · Why: {', '.join(j['matched_on'])}",
               f"- Apply: {j['apply_url']} · Emails in post: {'; '.join(j['emails']) or 'none (platform/website apply)'}", "",
               "> " + j["description"][:500], ""]
    Path("MULTI_SHORTLIST.md").write_text("\n".join(md), encoding="utf-8")
    print(f"pool={len(pool)} india_ok_non_senior={len(jobs)} top_score={jobs[0]['score'] if jobs else 0} score>=8={sum(1 for j in jobs if j['score']>=8)}")

if __name__ == "__main__":
    main()
