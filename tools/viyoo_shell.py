"""Opt-in relay for an empty, successful public document in an isolated offline renderer."""

import base64
import json
import re
import time

from viyoo_acquire import DENIAL, Stop, checked


def render_shell(guard, page, html, ordinary, send, receive, counters):
    """Only call with Guard.fetch output. Require an externally enforced deadline and no browser egress."""
    checked(page)
    if (
        ordinary.strip()
        or DENIAL.search(html)
        or not re.search(r"<script\b", html, re.IGNORECASE)
        or re.search(
            r"<(p|article|main|table|iframe|noscript|form)\b", html, re.IGNORECASE
        )
    ):
        raise Stop("ineligible")
    deadline = time.monotonic() + 155
    cache = {}
    size = 0
    send(json.dumps({"url": page, "html": html}))
    for _ in range(100):
        msg = json.loads(receive())
        if time.monotonic() > deadline:
            raise Stop("timeout")
        if "html" in msg:
            body = msg["html"]
            if len(body.encode()) > 3_000_000 or DENIAL.search(body):
                raise Stop("unusable")
            return body
        key = msg["url"], msg["kind"]
        if key not in cache:
            if len(cache) >= 24 or size > 7_500_000:
                raise Stop("budget")
            raw, mime = guard.asset(page, *key, counters)
            size += len(raw)
            counters["asset_bytes"] = size
            cache[key] = json.dumps(
                {"type": mime, "body": base64.b64encode(raw).decode()}
            )
        send(cache[key])
    raise Stop("budget")
