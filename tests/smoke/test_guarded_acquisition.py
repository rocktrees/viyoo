import gzip
import io
import json
import sys
import unittest
import urllib.error
from email.message import Message
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_acquire import LIMIT, Guard, PublicPolicy, Stop, delay, http_hold
from viyoo_shell import render_shell
from viyoo_structure import extract, match_row, pipe_view

URL = "https://public.example/path"
SHELL = "<script src='/a.js'></script>"


def response(raw=b"ok", *, url=URL, mime="text/html", encoding="identity"):
    fp = io.BytesIO(raw)
    fp.headers = Message()
    fp.headers["Content-Type"] = mime
    fp.headers["Content-Encoding"] = encoding
    fp.status = 200
    fp.geturl = lambda: url
    return fp


def error(status, **headers):
    return urllib.error.HTTPError(
        URL, status, "stop", headers, io.BytesIO(b"never use")
    )


class ResponsePolicy(unittest.TestCase):
    def test_existing_http_holds_are_available_without_a_second_fetch(self):
        for code in (401, 402, 403, 407, 451):
            self.assertEqual(http_hold(code), 3600)
        for code in (429, 503):
            self.assertEqual(http_hold(code), 900)
        for code in (404, 408, 500, 502, 504):
            self.assertEqual(http_hold(code), 0)
            self.assertEqual(http_hold(code, "60"), 3600)


class Acquisition(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.allow = Mock(return_value=True)
        self.guard = Guard(self.allow, "Test", client=self.client, clock=lambda: 100)

    def test_stops_without_transport(self):
        for url in (
            "http://host.example",
            "https://a@host.example",
            "https://127.0.0.1",
            "https://example.org:443",
            "https://example.org\\fake",
        ):
            with self.assertRaises(Stop):
                self.guard.fetch(url, {})
        self.allow.return_value = False
        with self.assertRaises(Stop):
            self.guard.fetch(URL, {})
        self.client.open.assert_not_called()

    def test_denials(self):
        for code in (401, 402, 403, 407, 429, 451, 503, 504):
            g = Guard(self.allow, "Test", client=self.client, clock=lambda: 100)
            self.client.open.side_effect = error(code, **{"Retry-After": "9999"})
            c = {}
            with self.assertRaisesRegex(Stop, "http_"):
                g.fetch(URL, c)
            with self.assertRaisesRegex(Stop, "cooldown"):
                g.asset(URL, URL + ".js", "script", c)
            self.assertEqual(c, {"requests": 1})
            self.assertEqual(g.until["public.example"], 10099)
        self.assertEqual(delay("Thu, 01 Jan 1970 01:00:00 GMT", 100, 900), 3500)
        self.assertEqual(delay("-10", 100, 900), 900)

    def test_denial_without_header(self):
        self.client.open.side_effect = error(403)
        with self.assertRaisesRegex(Stop, "http_403"):
            self.guard.fetch(URL, {})
        with self.assertRaisesRegex(Stop, "cooldown"):
            self.guard.fetch(URL + "/second", {})
        self.client.open.assert_called_once()

    @patch("viyoo_acquire.time.sleep")
    def test_one_transient_retry(self, sleep):
        self.client.open.side_effect = [error(502), error(504)]
        c = {}
        with self.assertRaisesRegex(Stop, "http_504"):
            self.guard.fetch(URL, c)
        self.assertEqual(c, {"requests": 2, "retry": 1})
        self.assertEqual(self.allow.call_count, 2)

    def test_recheck_policy_and_redirect(self):
        self.client.open.side_effect = [
            error(301, Location=URL + "/"),
            response(gzip.compress(b"yes"), url=URL + "/", encoding="gzip"),
        ]
        self.assertEqual(self.guard.fetch(URL, {}), ("yes", URL + "/"))
        self.allow.assert_called_with(URL + "/")
        for dest in ("https://other.example/path", "/changed", URL + "?new=1"):
            self.client.open.side_effect = error(302, Location=dest)
            with self.assertRaises(Stop):
                self.guard.fetch(URL, {})

    def test_challenge_and_limits(self):
        for body in (
            b"<title>Just a moment...</title>",
            b"<h1>Access denied</h1>",
            b"Verify that you are human",
        ):
            self.client.open.return_value = response(body)
            g = Guard(self.allow, "Test", client=self.client)
            with self.assertRaisesRegex(Stop, "challenge"):
                g.fetch(URL, {})
        for fp in (
            response(b"x" * (LIMIT + 1)),
            response(gzip.compress(b"y" * (LIMIT + 1)), encoding="gzip"),
            response(mime="image/jpeg"),
        ):
            self.client.open.return_value = fp
            with self.assertRaises(Stop):
                self.guard.fetch(URL, {})

    def test_robots_failure_holds(self):
        for exc in (error(403), error(429), error(503), TimeoutError()):
            self.client.open.side_effect = exc
            policy = PublicPolicy(self.allow, Mock(), "Test", client=self.client)
            self.assertFalse(policy.allowed(URL))
            self.assertFalse(policy.allowed(URL))
        self.assertEqual(self.client.open.call_count, 4)

    def test_robots_paths(self):
        wait = Mock()
        policy = PublicPolicy(self.allow, wait, "Test", client=self.client)
        self.client.open.return_value = response(
            b"User-agent: *\nDisallow: /path\nCrawl-delay: 9",
            url="https://public.example/robots.txt",
            mime="text/plain",
        )
        self.assertFalse(policy.allowed(URL))
        self.assertTrue(policy.allowed("https://public.example/free"))
        wait.assert_called_with("public.example", 9)
        self.client.open.assert_called_once()

    def test_opt_in_asset_schedule(self):
        origin = "https://public.example"
        for enabled, timing, expected in [
            (False, "", 3.5),
            (True, "", 0.5),
            (True, "Crawl-delay: 8", 8),
            (True, "Crawl-delay: 1.5", 3.5),
            (True, "Request-rate: 2/12", 6),
            (True, "Request-rate: 4/1", 3.5),
        ]:
            with self.subTest(enabled=enabled, timing=timing):
                wait = Mock()
                policy = PublicPolicy(self.allow, wait, "Test", client=self.client)
                guard = Guard(
                    policy.allowed, "Test", client=self.client, pace_assets=enabled
                )
                robots = ("User-agent: *\nDisallow: /private\n" + timing).encode()
                self.client.open.side_effect = [
                    response(robots, url=origin + "/robots.txt", mime="text/plain"),
                    response(),
                    response(url=URL + ".js", mime="text/javascript"),
                    response(),
                ]
                guard.fetch(URL, {})
                guard.asset(URL, URL + ".js", "script", {})
                guard.fetch(URL, {})
                self.assertEqual(
                    [c.args[1] for c in wait.call_args_list],
                    [3.5, max(expected, 3.5), expected, max(expected, 3.5)],
                )
                with self.assertRaisesRegex(Stop, "policy"):
                    guard.asset(URL, origin + "/private.js", "script", {})

    def test_no_asset_speedup_on_missing_robots(self):
        wait = Mock()
        policy = PublicPolicy(self.allow, wait, "Test", client=self.client)
        guard = Guard(policy.allowed, "Test", client=self.client, pace_assets=True)
        self.client.open.side_effect = [
            error(404), response(url=URL + ".css", mime="text/css")
        ]
        guard.asset(URL, URL + ".css", "stylesheet", {})
        self.assertEqual([c.args[1] for c in wait.call_args_list], [3.5, 3.5])

    def test_empty_shell_only(self):
        send = Mock()
        for html, text in (
            (SHELL, "exists"),
            ("Access denied" + SHELL, ""),
            (SHELL + "<form>", ""),
            ("", ""),
        ):
            with self.assertRaisesRegex(Stop, "ineligible"):
                render_shell(self.guard, URL, html, text, send, None, {})
        send.assert_not_called()
        for path in (
            "https://other.example/a.js",
            URL + ".js?secret",
            URL + "/../a.js",
            URL + ".css",
            URL + ".json",
        ):
            with self.assertRaises(Stop):
                self.guard.asset(URL, path, "script", {})
        self.client.open.assert_not_called()

    def test_shell_cache(self):
        req = json.dumps({"kind": "script", "url": URL + ".js"})
        stream = iter([req, req, json.dumps({"html": "ok"})])
        self.client.open.return_value = response(
            b"js", url=URL + ".js", mime="text/javascript"
        )
        c = {}
        self.assertEqual(
            render_shell(self.guard, URL, SHELL, "", Mock(), stream.__next__, c), "ok"
        )
        self.assertEqual(c, {"requests": 1, "asset_bytes": 2})


class Rows(unittest.TestCase):
    html = "<table><tr><th>Name</th><th>Value</th></tr><tr><th scope='row'>A</th><td>1–3 <b>mm</b></td></tr></table>"
    text = "Name Value A 1–3 mm"

    def test_exact(self):
        rows = extract(self.html, self.text)
        self.assertEqual(
            match_row(rows, "A | 1–3 mm")["fields"], {"Name": "A", "Value": "1–3 mm"}
        )
        for q in ("A | 1–3", "1–3 mm | A", "A | 1–3 cm", "A 1–3 mm"):
            self.assertIsNone(match_row(rows, q))
        self.assertIsNone(match_row(rows * 2, "A | 1–3 mm"))

    def test_omissions(self):
        for variant in (
            "<td colspan='2'>",
            "<td hidden>",
            "<td><table></table>",
            "<td><br>",
            "<td><img>",
            "<td><td>",
            "<td><script></script>",
            "<td aria-hidden='TRUE'>",
        ):
            self.assertFalse(extract(self.html.replace("<td>", variant), self.text))
        self.assertFalse(extract("<div hidden>" + self.html + "</div>", self.text))
        self.assertFalse(
            extract(
                self.html.replace("Value", "name"), self.text.replace("Value", "name")
            )
        )
        for text in (self.text + " " + self.text, self.text + "2", self.text[:-1]):
            self.assertFalse(extract(self.html, text))


class EvidenceView(unittest.TestCase):
    html = "<table><tr><th>A</th><th>B</th></tr><tr><td>X</td><td>Y</td></tr></table>"
    text = "Title\r\nA\tB\r\nX\tY\r\nOther\tdata"

    def test_only_witnessed_data_row(self):
        view = pipe_view(self.html, self.text)
        self.assertEqual(view, self.text.replace("X\tY", "X | Y"))
        self.assertEqual(pipe_view(self.html, view), view)
        self.assertEqual(extract(self.html, self.text)[0]["witness"], "X Y")

    def test_ambiguous_partial_and_unwitnessed(self):
        for text in (
            self.text + "\nX\tY",
            self.text.replace("X\tY", "X\tY extra"),
            self.text.replace("X\tY", "X Y"),
            self.text.replace("X\tY", "X\nY"),
            self.text.replace("A", "C"),
        ):
            self.assertEqual(pipe_view(self.html, text), text)
        for value in ("X|Z", "X | Z"):
            text = self.text.replace("X", value)
            self.assertEqual(pipe_view(self.html.replace("X", value), text), text)


if __name__ == "__main__":
    unittest.main()
