"""Check GradSPro + Wellfound session health from exported cookie files.
Usage: python session_check.py [--keepalive]
Exit 1 if any session dead (for Task Scheduler / scripting).
Note: both sites login via Google SSO only, so password auto-login is not possible;
long-lived sessions come from a persistent browser profile (see wf_profile/ in wellfound_apply.py),
and --keepalive pings may slide server-side expiry.
"""
import json, re, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}

def cookies(path):
    out, expiry = {}, None
    if not Path(path).exists(): return out, expiry
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip(): continue
        f = line.split("\t")
        if len(f) >= 7:
            out[f[5]] = f[6]
            if f[5] in ("HPSESSID", "TAsessionID") and f[4].isdigit(): expiry = int(f[4])
    return out, expiry

def get(url, ck, accept=None):
    h = {**UA, "Cookie": "; ".join(f"{k}={v}" for k, v in ck.items())}
    if accept: h["Accept"] = accept
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=30) as r:
            return r.status, r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)

def main():
    keepalive = "--keepalive" in sys.argv
    dead = False
    # GradSPro: API probe
    ck, exp = cookies("gradspro.com_cookies.txt")
    code, body = get("https://gradspro.com/api/posts.php?limit=1", ck, "application/json")
    ok = code == 200 and '"ok":true' in body
    days = (datetime.fromtimestamp(exp, timezone.utc) - datetime.now(timezone.utc)).days if exp else "?"
    print(f"GradSPro : {'OK' if ok else 'EXPIRED'} (cookie-file expiry in ~{days}d, API probe HTTP {code})")
    dead |= not ok
    if keepalive and ok: get("https://gradspro.com/feed", ck)
    # Wellfound: SSR probe (currentCandidate present when logged in)
    ck, exp = cookies("wellfound.com_cookies.txt")
    code, body = get("https://wellfound.com/jobs", ck)
    name = re.search(r'"name":"(Saumya Patel)"', body)
    ok = bool(name)
    days = (datetime.fromtimestamp(exp, timezone.utc) - datetime.now(timezone.utc)).days if exp else "?"
    print(f"Wellfound: {'OK (' + name.group(1) + ')' if ok else 'EXPIRED'} (cookie-file expiry in ~{days}d, SSR probe HTTP {code})")
    dead |= not ok
    if keepalive and ok: get("https://wellfound.com/jobs", ck)
    if dead:
        print("\nRe-export cookies: log in in Chrome -> F12 -> Application -> Cookies -> copy HPSESSID / TAsessionID "
              "into gradspro.com_cookies.txt / wellfound.com_cookies.txt")
    sys.exit(1 if dead else 0)

if __name__ == "__main__":
    main()
