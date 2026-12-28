"""Opt-in HTTP transport for Viyoo readers. The caller supplies public URL and robots policy."""
import gzip
import io
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlsplit

LIMIT = 2_500_000
DENIAL = re.compile(r"(?i)\b(access denied|verify (?:that )?you are human|captcha required|"
                    r"too many requests|request blocked|checking your browser|just a moment\.\.\.)\b")


class Stop(Exception):
    """Policy or acquisition failure. Never pass an HTTP error body to extraction."""


def delay(header, now, floor):
    value = (header or "").strip()
    if re.fullmatch("[0-9]+", value):
        return max(floor, int(value)) if len(value) < 16 else float("inf")
    try:
        end = parsedate_to_datetime(value)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        return max(floor, end.timestamp() - now)
    except (TypeError, ValueError, OverflowError):
        return floor


class Exact(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class Guard:
    """One per crawl. Serialize requests per origin, sharing cooldowns within the crawl."""

    def __init__(self, authorize, agent, *, clock=time.time, client=None):
        self.authorize = authorize
        self.agent = agent
        self.clock = clock
        self.client = client or urllib.request.build_opener(Exact, urllib.request.ProxyHandler({}))
        self.until = {}
        self.locks = {}
        self.lock = threading.Lock()

    def pause(self, origin, header, minimum):
        now = self.clock()
        self.until[origin] = max(self.until.get(origin, 0), now + delay(header, now, minimum))

    def fetch(self, url, counters):
        origin = urlsplit(url)
        if origin.scheme != "https" or not origin.hostname or origin.netloc != origin.hostname:
            raise Stop("policy")
        key = origin.hostname
        with self.lock:
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            for hop in range(3):
                if self.until.get(key, 0) > self.clock():
                    raise Stop("cooldown")
                # Check DNS, URL policy, robots and host pacing on EVERY hop.
                if not self.authorize(url):
                    raise Stop("policy")
                req = urllib.request.Request(url, headers={"User-Agent": self.agent,
                    "Accept": "text/html,application/xhtml+xml", "Accept-Language":"en-US,en;q=0.9",
                    "Accept-Encoding":"gzip"})
                counters["requests"] = counters.get("requests", 0) + 1
                try:
                    response = self.client.open(req, timeout=15)
                except urllib.error.HTTPError as exc:
                    with exc:
                        header = exc.headers.get("Retry-After")
                        if exc.code in (301, 302, 303, 307, 308) and not header:
                            dest = urljoin(url, exc.headers.get("Location", ""))
                            target = urlsplit(dest)
                            if (not hop and target.scheme == origin.scheme and target.netloc == key
                                    and not target.query and not target.fragment
                                    and target.path.rstrip("/") == origin.path.rstrip("/")
                                    and dest != url):
                                url = dest
                                continue
                            raise Stop("redirect") from None
                        if exc.code in (401, 403, 429, 451, 503) or header:
                            self.pause(key, header, 900 if exc.code in (429, 503) else 3600)
                        if exc.code in (502, 504) and not header and not counters.get("retry"):
                            counters["retry"] = 1
                            time.sleep(1)
                            continue
                        raise Stop("http_" + str(exc.code)) from None
                with response:
                    if response.status != 200 or response.geturl() != url:
                        raise Stop("unexpected_response")
                    h = response.headers
                    if h.get_content_type() not in ("text/html","application/xhtml+xml"):
                        raise Stop("mime")
                    raw = response.read(LIMIT + 1)
                    if len(raw) > LIMIT:
                        raise Stop("oversize")
                    encoding = h.get("Content-Encoding", "identity").lower()
                    if encoding == "gzip":
                        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                            raw = stream.read(LIMIT + 1)
                    elif encoding != "identity":
                        raise Stop("encoding")
                    if len(raw) > LIMIT:
                        raise Stop("oversize")
                    html = raw.decode(h.get_content_charset() or "utf-8", "strict")
                    if len(html.encode()) > 3_000_000:
                        raise Stop("oversize")
                    title = re.search(r"<title\b[^>]*>([^<]*)", html, re.I)
                    if h.get("cf-mitigated") == "challenge" or (title and DENIAL.search(title[1])):
                        self.pause(key, h.get("Retry-After"), 3600)
                        raise Stop("challenge")
                    return html, url
            raise Stop("limit")
