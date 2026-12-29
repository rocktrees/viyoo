"""Opt-in public HTTPS acquisition. The caller owns DNS, egress, robots and pacing."""

import gzip
import io
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.parse import urljoin, urlsplit

LIMIT = 2_500_000
DENIAL = re.compile(
    r"(?i)\b(access denied|verify (?:that )?you are human|captcha required|"
    r"too many requests|request blocked|checking your browser|just a moment)\b"
)
DOCUMENT = ("text/html", "application/xhtml+xml")
ASSETS = {
    "script": ("text/javascript", "application/javascript"),
    "stylesheet": ("text/css",),
}


class Stop(Exception):
    """Policy or acquisition failure. Never pass an HTTP error body to extraction."""


def http_hold(status, retry_after=None):
    """Default pause in seconds for an HTTP error, or zero for no extra hold.

    Pass the original Retry-After to the guard's pause handler as well.
    A zero result grants no permission to retry or to extract an error body.
    """
    if status in (429, 503):
        return 900
    if status in (401, 402, 403, 407, 451) or retry_after:
        return 3600
    return 0


def checked(url):
    try:
        p = urlsplit(url)
        if (
            p.scheme == "https"
            and p.hostname
            and p.netloc == p.hostname
            and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", p.netloc)
            and len(url) <= 2048
            and not re.search(r"[\x00-\x20\x7f\\#]", url)
        ):
            return p
    except ValueError:
        pass
    raise Stop("policy")


def delay(header, now, floor):
    value = (header or "").strip()
    if re.fullmatch("[0-9]+", value):
        return max(floor, int(value)) if len(value) < 16 else float("inf")
    try:
        end = parsedate_to_datetime(value)
        if end.tzinfo is None:
            end = end.replace(tzinfo=UTC)
        return max(floor, end.timestamp() - now)
    except (TypeError, ValueError, OverflowError):
        return floor


class Exact(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def unpack(response, types):
    h = response.headers
    mime = h.get_content_type()
    if mime not in types:
        raise Stop("mime")
    raw = response.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise Stop("oversize")
    encoding = h.get("Content-Encoding", "identity").lower().strip()
    if encoding == "gzip":
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
            raw = stream.read(LIMIT + 1)
    elif encoding != "identity":
        raise Stop("encoding")
    if len(raw) > LIMIT:
        raise Stop("oversize")
    return raw, mime


def _fresh_until(headers, start, now):
    """Only explicitly fresh, anonymous static assets for this one crawl."""
    directives = [
        item.strip().lower()
        for value in headers.get_all("Cache-Control", [])
        for item in value.split(",")
    ]
    ages = [x for x in directives if x.startswith("max-age=")]
    if (
        len(ages) != 1
        or not re.fullmatch(r"max-age=[0-9]{1,10}", ages[0])
        or any(
            x not in ("public", "immutable", "must-revalidate", ages[0])
            for x in directives
        )
        or any(k in headers for k in ("Set-Cookie", "Pragma", "Content-Range"))
        or any(
            x.strip().lower() != "accept-encoding"
            for value in headers.get_all("Vary", [])
            for x in value.split(",")
        )
        or len(headers.get_all("Date", [])) != 1
        or len(headers.get_all("Age", [])) > 1
        or not re.fullmatch("[0-9]{1,10}", headers.get("Age", "0"))
    ):
        return 0
    try:
        stamp = parsedate_to_datetime(headers["Date"])
        if stamp.tzinfo is None or stamp.timestamp() > now + 5:
            return 0
        age = max(0, now - stamp.timestamp(), int(headers.get("Age", "0")))
        return start + min(600, int(ages[0][8:]) - age)
    except (TypeError, ValueError, OverflowError, OSError):
        return 0


class Guard:
    """One per crawl. Serialize requests per origin and share cooldowns within the crawl."""

    def __init__(
        self,
        authorize,
        agent,
        *,
        clock=time.time,
        client=None,
        reuse_assets=False,
        pace_assets=False,
    ):
        self.authorize = authorize
        self.agent = agent
        self.clock = clock
        self.client = client or urllib.request.build_opener(
            Exact, urllib.request.ProxyHandler({})
        )
        self.assets = {} if reuse_assets else None
        self.pace_assets = pace_assets
        self.until = {}
        self.locks = {}
        self.lock = threading.Lock()

    def pause(self, origin, header, minimum):
        now = self.clock()
        self.until[origin] = max(
            self.until.get(origin, 0), now + delay(header, now, minimum)
        )

    def fetch(self, url, counters):
        return self._get(url, counters, DOCUMENT)

    def asset(self, page, url, kind, counters):
        origin = checked(page)
        asset = checked(url)
        suffix = {"script": (".js", ".mjs"), "stylesheet": (".css",)}.get(kind)
        if (
            not suffix
            or origin.netloc != asset.netloc
            or asset.query
            or not re.fullmatch(r"/[a-zA-Z0-9_/.-]+", asset.path)
            or ".." in asset.path
            or not asset.path.endswith(suffix)
        ):
            raise Stop("asset_policy")
        return self._get(url, counters, ASSETS[kind])

    def _get(self, url, counters, types):
        origin = checked(url)
        key = origin.hostname
        with self.lock:
            lock = self.locks.setdefault(key, threading.Lock())
        retried = False
        with lock:
            for hop in range(3):
                if self.until.get(key, 0) > self.clock():
                    raise Stop("cooldown")
                cache_key = (url, types)
                if types != DOCUMENT and self.assets is not None:
                    with self.lock:
                        entry = self.assets.get(cache_key)
                    if entry and entry[0] > self.clock():
                        if not self.authorize(url, cached=True):
                            raise Stop("policy")
                        if entry[0] > self.clock():
                            counters["asset_hits"] = counters.get("asset_hits", 0) + 1
                            return entry[1], entry[2]
                if types != DOCUMENT and self.pace_assets:
                    allowed = self.authorize(url, asset=True)
                else:
                    allowed = self.authorize(url)
                if not allowed:
                    raise Stop("policy")
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": self.agent,
                        "Accept": ",".join(types),
                        "Accept-Language": "en-US,en;q=0.9",
                        "Accept-Encoding": "gzip",
                    },
                )
                counters["requests"] = counters.get("requests", 0) + 1
                start = self.clock()
                try:
                    response = self.client.open(req, timeout=15)
                except urllib.error.HTTPError as exc:
                    with exc:
                        header = exc.headers.get("Retry-After")
                        if exc.code in (301, 302, 303, 307, 308) and not header:
                            dest = urljoin(url, exc.headers.get("Location", ""))
                            target = checked(dest)
                            if (
                                types == DOCUMENT
                                and not hop
                                and target.netloc == key
                                and target.query == origin.query
                                and dest != url
                                and target.path
                                in (origin.path + "/", origin.path.removesuffix("/"))
                                and target.path != origin.path
                            ):
                                url = dest
                                continue
                            raise Stop("redirect") from None
                        hold = http_hold(exc.code, header)
                        if hold:
                            self.pause(key, header, hold)
                        if (
                            exc.code in (502, 504)
                            and not header
                            and not retried
                            and types == DOCUMENT
                        ):
                            retried = True
                            counters["retry"] = counters.get("retry", 0) + 1
                            time.sleep(1)
                            continue
                        raise Stop("http_" + str(exc.code)) from None
                with response:
                    if response.status != 200 or response.geturl() != url:
                        raise Stop("unexpected_response")
                    h = response.headers
                    if h.get("cf-mitigated", "").lower() == "challenge" or h.get(
                        "Retry-After"
                    ):
                        self.pause(key, h.get("Retry-After"), 3600)
                        raise Stop("challenge")
                    raw, mime = unpack(response, types)
                    if types != DOCUMENT:
                        if self.assets is not None:
                            now = self.clock()
                            until = _fresh_until(h, start, now)
                            if until > now:
                                with self.lock:
                                    for k in list(self.assets):
                                        if self.assets[k][0] <= now:
                                            del self.assets[k]
                                    if (
                                        len(self.assets) < 24
                                        and len(raw)
                                        + sum(len(e[1]) for e in self.assets.values())
                                        <= 7_500_000
                                    ):
                                        self.assets[cache_key] = (until, raw, mime)
                        return raw, mime
                    html = raw.decode(h.get_content_charset() or "utf-8", "strict")
                    if len(html.encode()) > 3_000_000:
                        raise Stop("oversize")
                    title = re.search(r"<title\b[^>]*>([^<]*)", html, re.IGNORECASE)
                    headline = re.search(r"<h1\b[^>]*>([^<]*)", html, re.IGNORECASE)
                    if any(
                        tag and DENIAL.search(unescape(tag[1]))
                        for tag in (title, headline)
                    ) or (not title and DENIAL.search(unescape(html[:1000]))):
                        self.pause(key, None, 3600)
                        raise Stop("challenge")
                    return html, url
            raise Stop("limit")


class PublicPolicy:
    """Per-run robots decisions for guarded public requests. Unknown policy means hold."""

    def __init__(self, public, wait, agent, *, client=None, clock=time.monotonic):
        self.public, self.wait, self.agent = public, wait, agent
        self.client = client or urllib.request.build_opener(
            Exact, urllib.request.ProxyHandler({})
        )
        self.cache = {}
        self.asset_hosts = set()
        self.clock = clock

    def _robots(self, key):
        from urllib.robotparser import RobotFileParser

        url = "https://" + key + "/robots.txt"
        policy = RobotFileParser(url)
        req = urllib.request.Request(url, headers={"User-Agent": self.agent})
        self.wait(key, 3.5)
        try:
            with self.client.open(req, timeout=12) as response:
                if (
                    response.status != 200
                    or response.geturl() != url
                    or response.headers.get("Retry-After")
                ):
                    return None
                data = response.read(512001)
                if (
                    len(data) > 512000
                    or response.headers.get("cf-mitigated")
                    or response.headers.get_content_type() != "text/plain"
                ):
                    return None
                text = data.decode("utf-8-sig")
                if DENIAL.search(text) or ("<html" in text.casefold()):
                    return None
                policy.parse(text.splitlines())
                # Any timing hint, even one robotparser cannot interpret, keeps
                # the standard host schedule. No speedup on missing robots.
                if not re.search(r"crawl[-_ ]*delay|request[-_ ]*rate", text, re.I):
                    self.asset_hosts.add(key)
        except urllib.error.HTTPError as exc:
            with exc:
                if exc.code not in (404, 410) or exc.headers.get("Retry-After"):
                    return None
                policy.allow_all = True
        except (OSError, ValueError):
            return None
        return policy

    def allowed(self, url, *, cached=False, asset=False):
        key = checked(url).hostname
        if not self.public(url):
            return False
        if key not in self.cache:
            self.cache[key] = (self.clock(), self._robots(key))
        when, policy = self.cache[key]
        # Expired entries remain on hold for this run. Never probe a denied site again.
        if (
            not policy
            or self.clock() - when >= 3600
            or not policy.can_fetch(self.agent, url)
        ):
            return False
        floor = 0.5 if asset and key in self.asset_hosts else 3.5
        delay = max(floor, policy.crawl_delay(self.agent) or 0)
        rate = policy.request_rate(self.agent)
        if rate:
            if rate.requests <= 0:
                return False
            delay = max(delay, rate.seconds / rate.requests)
        if delay > 30:
            return False
        if not cached:
            self.wait(key, delay)
        return True
