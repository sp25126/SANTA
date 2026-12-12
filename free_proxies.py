"""
100% free public proxy fetcher & validator.
Pulls fresh HTTP/HTTPS proxies from open public feeds, tests them concurrently,
and writes only fast, working proxies to proxies.txt (zero paid services).
"""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional

import httpx

from config import PROXIES_FILE

FREE_PROXY_FEEDS = [
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=5000&country=all&ssl=all&anonymity=elite",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
]

TEST_URL = "https://httpbin.org/ip"


def _fetch_raw_candidates(max_per_feed: int = 80) -> List[str]:
    candidates = set()
    for feed in FREE_PROXY_FEEDS:
        try:
            with httpx.Client(timeout=10.0) as client:
                r = client.get(feed)
                if r.status_code == 200:
                    lines = [ln.strip() for ln in r.text.splitlines() if ln.strip() and ":" in ln]
                    for ln in lines[:max_per_feed]:
                        if not ln.startswith("#"):
                            candidates.add(f"http://{ln}" if "://" not in ln else ln)
        except Exception:
            continue
    return list(candidates)


def _test_proxy(proxy_url: str) -> Optional[str]:
    try:
        with httpx.Client(proxy=proxy_url, timeout=3.5) as client:
            r = client.get(TEST_URL)
            if r.status_code == 200 and "origin" in r.text:
                return proxy_url
    except Exception:
        pass
    return None


def refresh_free_proxies(target_count: int = 12, max_workers: int = 40) -> List[str]:
    """Fetch, test, and save working free proxies into proxies.txt."""
    raw = _fetch_raw_candidates(max_per_feed=50)
    if not raw:
        print("Could not fetch free proxy feeds right now.")
        return []

    print(f"Testing {len(raw)} free public proxies (looking for up to {target_count} fast ones)...")
    working: List[str] = []

    pool = ThreadPoolExecutor(max_workers=max_workers)
    try:
        futures = {pool.submit(_test_proxy, p): p for p in raw}
        for fut in as_completed(futures, timeout=18):
            res = fut.result()
            if res:
                working.append(res)
                if len(working) >= target_count:
                    break
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    with open(PROXIES_FILE, "w", encoding="utf-8") as f:
        f.write("# Auto-populated free working proxies (refresh anytime with --refresh-proxies)\n")
        for p in working:
            f.write(f"{p}\n")

    print(f"Saved {len(working)} working free proxies -> {PROXIES_FILE.name}")
    return working
