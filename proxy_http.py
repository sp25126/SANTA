"""
Proxy rotation and stealth HTTP client (pure httpx, zero Selenium/Playwright).
Supports HTTP/HTTPS/SOCKS5 proxies from proxies.txt and injects rotated
HTTP_PROXY / HTTPS_PROXY env vars for agent-reach subprocesses.
"""

import os
import random
import time
from pathlib import Path
from typing import Dict, List, Optional

import httpx

from config import HTTP_TIMEOUT_SECONDS, MAX_DELAY_SECONDS, MIN_DELAY_SECONDS, PROXIES_FILE

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_6) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Safari/605.1.15",
]

CAPTCHA_MARKERS = (
    "cf-turnstile",
    "g-recaptcha",
    "hcaptcha",
    "verify you are human",
    "checking your browser before accessing",
    "attention required! | cloudflare",
)


def _normalize_proxy(raw: str) -> Optional[str]:
    line = raw.strip()
    if not line or line.startswith("#"):
        return None
    if "://" not in line:
        # Support host:port or host:port:user:pass
        parts = line.split(":")
        if len(parts) == 2:
            return f"http://{parts[0]}:{parts[1]}"
        if len(parts) == 4:
            return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        return f"http://{line}"
    return line


class ProxyRotator:
    """Round-robin + jitter proxy rotator with temporary cooldown on failures."""

    def __init__(self, proxies_file: Path = PROXIES_FILE):
        self.proxies: List[str] = []
        self.cooldown_until: Dict[str, float] = {}
        self._index = 0
        if proxies_file.exists():
            with open(proxies_file, "r", encoding="utf-8") as f:
                for line in f:
                    p = _normalize_proxy(line)
                    if p:
                        self.proxies.append(p)
        random.shuffle(self.proxies)

    @property
    def has_proxies(self) -> bool:
        return len(self.proxies) > 0

    def next_proxy(self) -> Optional[str]:
        if not self.proxies:
            return None
        now = time.time()
        for _ in range(len(self.proxies)):
            candidate = self.proxies[self._index % len(self.proxies)]
            self._index += 1
            if self.cooldown_until.get(candidate, 0) <= now:
                return candidate
        # If all proxies are on cooldown, pick the one with earliest expiry
        return min(self.proxies, key=lambda p: self.cooldown_until.get(p, 0))

    def mark_failed(self, proxy: Optional[str], cooldown_seconds: int = 120) -> None:
        if proxy:
            self.cooldown_until[proxy] = time.time() + cooldown_seconds

    def get_subprocess_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        proxy = self.next_proxy()
        if proxy:
            env["HTTP_PROXY"] = proxy
            env["HTTPS_PROXY"] = proxy
        return env


class StealthHttpClient:
    """
    Polite, rotating-header, proxy-routed HTTP client using httpx.
    Never uses Selenium or Playwright. Stops cleanly on CAPTCHA/block pages.
    """

    def __init__(self, rotator: Optional[ProxyRotator] = None):
        self.rotator = rotator or ProxyRotator()
        self._last_request_ts = 0.0

    def _pace(self) -> None:
        elapsed = time.time() - self._last_request_ts
        target_delay = random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS)
        if elapsed < target_delay:
            time.sleep(target_delay - elapsed)
        self._last_request_ts = time.time()

    def _headers(self) -> Dict[str, str]:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }

    def get(self, url: str, retries: int = 2) -> Optional[httpx.Response]:
        """Fetch URL with proxy rotation and polite backoff. Returns None on block/failure."""
        for attempt in range(retries + 1):
            self._pace()
            proxy = self.rotator.next_proxy()
            try:
                client_kwargs = {
                    "timeout": HTTP_TIMEOUT_SECONDS,
                    "follow_redirects": True,
                    "headers": self._headers(),
                }
                if proxy:
                    client_kwargs["proxy"] = proxy

                with httpx.Client(**client_kwargs) as client:
                    resp = client.get(url)

                if resp.status_code in (429, 503):
                    self.rotator.mark_failed(proxy, cooldown_seconds=180)
                    time.sleep(2 ** (attempt + 1) + random.uniform(0.5, 1.5))
                    continue

                if resp.status_code in (401, 403, 404, 410):
                    return None

                lower_body = resp.text[:4000].lower()
                if any(marker in lower_body for marker in CAPTCHA_MARKERS):
                    # Circuit breaker: never bypass CAPTCHAs
                    self.rotator.mark_failed(proxy, cooldown_seconds=300)
                    return None

                if resp.status_code == 200:
                    return resp

            except (httpx.RequestError, httpx.HTTPStatusError):
                self.rotator.mark_failed(proxy, cooldown_seconds=90)
                if attempt < retries:
                    time.sleep(1.5 + random.uniform(0.3, 1.0))

        return None
