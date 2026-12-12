"""Wellfound remote sweep: SSR /jobs pages (Apollo state) -> remote + India-accepted ->
detail-page JSON-LD rescore. Writes wellfound_jobs.json/.csv + WELLFOUND_SHORTLIST.md.
Wellfound applications are mostly platform-apply; some postings give a direct email in the description.
"""
import csv, json, re, sys, time, urllib.request
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

sys.path.insert(0, '.')
from gradspro_jobs import STRONG

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
PAGES = int(sys.argv[1]) if len(sys.argv) > 1 else 8
DETAIL_CAP = 30
SENIOR_WORDS = ("senior", "staff", "principal", "lead", "head of", "director", "vp ", "architect")

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode("utf-8", "ignore")

def listings_from_ssr(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not m: return []
    data = json.loads(m.group(1))["props"]["pageProps"]["apolloState"]["data"]
    out = []
    for k, v in data.items():
        if k.startswith("JobListing:") and isinstance(v, dict) and v.get("title"):
            startup = data.get(v.get("startup", {}).get("__ref", ""), {})
            out.append({**v, "company": startup.get("name", ""), "company_slug": startup.get("slug", "")})
    return out

def detail(url):
    html = get(url)
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    if not m: return {}
    try: d = json.loads(m.group(1))
    except Exception: return {}
    desc = unescape(re.sub(r"<[^>]+>", " ", d.get("description", "")))
    desc = re.sub(r"\s+", " ", desc).strip()
    return {"company": d.get("hiringOrganization", {}).get("name", ""),
            "employment_type": d.get("employmentType", ""), "direct_apply": d.get("directApply", False),
            "description": desc, "emails": sorted(set(e.lower() for e in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", desc)))}

def kw_score(text):
    t = text.lower()
    s, why = 0, []
    for k, w in STRONG.items():
        if k in t: s += w; why.append(k)
    if any(w in t for w in SENIOR_WORDS): s -= 6; why.append("senior-title")
    return s, why

def main():
    pool = {}
    for page in range(1, PAGES + 1):
        url = "https://wellfound.com/jobs" if page == 1 else f"https://wellfound.com/jobs?page={page}"
        try:
            for j in listings_from_ssr(get(url)):
                pool[j["id"]] = j
        except Exception as e:
            print(f"page {page} failed: {e}", file=sys.stderr)
        time.sleep(0.5)
    cand = []
    for j in pool.values():
        accepted = [a.lower() for a in (j.get("acceptedRemoteLocationNames") or [])]
        india_ok = j.get("remote") and ("india" in accepted or "worldwide" in accepted or "anywhere" in accepted or "global" in accepted)
        if not india_ok: continue
        s, why = kw_score(j["title"])
        cand.append({**j, "title_score": s, "title_why": why})
    cand.sort(key=lambda x: -x["title_score"])
    print(f"pool={len(pool)} remote-india={len(cand)}", file=sys.stderr)
    jobs = []
    for j in cand[:DETAIL_CAP]:
        url = f"https://wellfound.com/jobs/{j['id']}-{j['slug']}"
        try: det = detail(url)
        except Exception as e: det = {}; print(f"detail {j['id']} failed: {e}", file=sys.stderr)
        s, why = kw_score(f"{j['title']} {det.get('description','')}")
        jobs.append({"id": j["id"], "title": j["title"], "company": det.get("company") or j.get("company", ""),
                     "url": url, "compensation": j.get("compensation", ""),
                     "location_names": j.get("locationNames", []), "accepted_remote": j.get("acceptedRemoteLocationNames", []),
                     "posted": datetime.fromtimestamp(j["liveStartAt"], timezone.utc).date().isoformat() if j.get("liveStartAt") else "",
                     "score": s, "matched_on": why, "emails": det.get("emails", []),
                     "employment_type": det.get("employment_type", ""), "direct_apply": det.get("direct_apply", False),
                     "description": det.get("description", "")[:4000]})
        time.sleep(0.5)
    jobs.sort(key=lambda x: -x["score"])
    Path("wellfound_jobs.json").write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")
    with open("wellfound_jobs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["score", "id", "posted", "title", "company", "compensation", "accepted_remote", "emails", "url"])
        for j in jobs: w.writerow([j["score"], j["id"], j["posted"], j["title"], j["company"], j["compensation"], ";".join(j["accepted_remote"]), ";".join(j["emails"]), j["url"]])
    md = [f"# Wellfound remote (India-ok) shortlist - scored vs resume", "",
          f"SSR pool {len(pool)} listings over {PAGES} pages; remote+India-accepted {len(cand)}; detail-scored top {len(jobs)}.", ""]
    for j in jobs[:15]:
        md += [f"## [{j['score']}] {j['title']} - {j['company']} (posted {j['posted']})",
               f"- Comp: {j['compensation'] or '-'} · Accepted remote: {', '.join(j['accepted_remote'])} · Type: {j['employment_type'] or '-'}",
               f"- Why: {', '.join(j['matched_on'])}",
               f"- Apply: {'; '.join(j['emails']) or ('Wellfound direct-apply / platform: '+j['url'])}",
               f"- {j['url']}", "", "> " + j["description"][:600], ""]
    Path("WELLFOUND_SHORTLIST.md").write_text("\n".join(md), encoding="utf-8")
    print(f"pool={len(pool)} remote_india={len(cand)} detailed={len(jobs)} top={jobs[0]['score'] if jobs else 0}")

if __name__ == "__main__":
    main()
