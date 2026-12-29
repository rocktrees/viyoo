import io
import sys
from email.message import Message
from pathlib import Path
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from viyoo_acquire import Guard, PublicPolicy, Stop

PAGE = "https://public.example/page"
ASSET = "https://public.example/index.js"


def reply(url=ASSET, **headers):
    stream = io.BytesIO(b"first")
    stream.status = 200
    stream.headers = Message()
    for k, v in {
        "Content-Type": "text/html" if url == PAGE else "text/javascript",
        "Date": "Thu, 01 Jan 1970 00:01:40 GMT",
        "Cache-Control": "max-age=60",
        **headers,
    }.items():
        stream.headers[k] = v
    stream.geturl = lambda: url
    return stream


class AssetReuse(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.allow = Mock(return_value=True)
        self.client = Mock()
        self.g = Guard(
            self.allow,
            "Test",
            clock=lambda: self.now,
            client=self.client,
            reuse_assets=True,
        )

    def get(self, guard=None):
        c = {}
        (guard or self.g).asset(PAGE, ASSET, "script", c)
        return c

    def test_age_and_permission(self):
        self.client.open.side_effect = [reply(Age="50"), reply()]
        self.assertEqual(self.get(), {"requests": 1})
        self.now += 9
        self.assertEqual(self.get(), {"asset_hits": 1})
        self.allow.assert_called_with(ASSET, cached=True)
        self.allow.return_value = False
        with self.assertRaisesRegex(Stop, "policy"):
            self.get()
        self.allow.return_value = True
        self.now += 1
        self.assertEqual(self.get(), {"requests": 1})
        self.g.pause("public.example", None, 900)
        with self.assertRaisesRegex(Stop, "cooldown"):
            self.get()

    def test_not_reusable(self):
        for k, v in [
            ("Cache-Control", x)
            for x in [
                "private, max-age=200",
                "max-age=200,no-cache",
                "no-store",
                "max-age=1,max-age=9",
                "max-age=+1",
                "max-age=0",
            ]
        ] + [
            ("Vary", "Cookie"),
            ("Vary", "*"),
            ("Set-Cookie", "a=b"),
            ("Age", "61"),
            ("Date", "bad"),
            ("Pragma", "no-cache"),
        ]:
            with self.subTest(k=k, v=v):
                self.client.open.side_effect = [reply(**{k: v})]
                self.assertEqual(self.get(), {"requests": 1})
                self.assertFalse(self.g.assets)

    def test_opt_in_static_only(self):
        self.client.open.side_effect = [reply(), reply(), reply(PAGE), reply(PAGE)]
        default = Guard(self.allow, "Test", clock=lambda: 100, client=self.client)
        self.get(default)
        self.get(default)
        for _ in range(2):
            self.g.fetch(PAGE, {})
        self.assertEqual(self.client.open.call_count, 4)
        self.assertFalse(self.g.assets)

    def test_public_policy_revalidates_without_network_wait(self):
        wait = Mock()
        check = Mock(return_value=True)
        public = PublicPolicy(check, wait, "Test", clock=lambda: self.now)
        public._robots = Mock(
            return_value=Mock(
                can_fetch=Mock(return_value=True),
                crawl_delay=Mock(return_value=None),
                request_rate=Mock(return_value=None),
            )
        )
        self.client.open.side_effect = [reply()]
        g = Guard(
            public.allowed,
            "Test",
            clock=lambda: self.now,
            client=self.client,
            reuse_assets=True,
        )
        self.get(g)
        self.get(g)
        wait.assert_called_once()
        self.assertEqual(check.call_count, 2)
        check.return_value = False
        with self.assertRaises(Stop):
            self.get(g)


if __name__ == "__main__":
    unittest.main()
