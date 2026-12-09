import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


class LiveServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls._temp.cleanup)
        cls.database = Path(cls._temp.name) / "test.sqlite3"
        cls._process = subprocess.Popen(
            [sys.executable, "server.py", "--port", "0", "--db", str(cls.database)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
        )
        cls.addClassCleanup(cls.stop)
        line = cls._process.stdout.readline()
        cls.origin = re.search(r"http://127\.0\.0\.1:\d+", line).group()

    @classmethod
    def stop(cls):
        cls._process.terminate()
        cls._process.wait(timeout=5)
        cls._process.stdout.close()

    def request(self, path, data=None, headers=None, method=None):
        request = Request(self.origin + path, data=data, headers=headers or {}, method=method)
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, response.headers, response.read()

    def post(self, email, origin=None):
        headers = {"Content-Type": "application/json"}
        if origin:
            headers["Origin"] = origin
        return self.request("/api/subscribe", json.dumps({"email": email}).encode(), headers)

    def test_home_and_assets(self):
        status, headers, content = self.request("/")
        self.assertEqual(200, status)
        self.assertIn(b"Notes from", content)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        for path in ["/styles.css", "/app.js", "/articles.js"]:
            with self.subTest(path=path):
                self.assertEqual(self.request(path)[0], 200)

    def test_same_origin_signup_is_idempotent_and_persisted(self):
        status1, headers, body1 = self.post("  Casey@Example.com  ", origin=self.origin)
        status2, _, body2 = self.post("casey@example.com", origin=self.origin)
        self.assertEqual((status1, status2), (200, 200))
        self.assertEqual(body1, body2)
        self.assertEqual(headers["Cache-Control"], "no-store")
        with sqlite3.connect(self.database) as conn:
            rows = conn.execute("SELECT email FROM subscriptions WHERE email=?", ("casey@example.com",)).fetchall()
        self.assertEqual(rows, [("casey@example.com",)])

    def test_invalid_email(self):
        for email in ["", "missing-domain", "a..b@example.test", "a@-b.test", []]:
            with self.subTest(email=email):
                self.assertEqual(400, self.post(email)[0])

    def test_request_constraints(self):
        for body, content_type, expected in [
            (b"bad json", "application/json", 400), (b"[]", "application/json", 400),
            (b"x" * 2050, "application/json", 413), (b"a=text", "text/plain", 415),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(expected, self.request("/api/subscribe", body, {"Content-Type": content_type})[0])
        self.assertEqual(403, self.post("someone@example.test", origin="https://not-devblog.example")[0])

    def test_health_and_storage_not_disclosed(self):
        status, headers, body = self.request("/api/health")
        self.assertEqual((status, json.loads(body)), (200, {"status": "ok"}))
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(404, self.request("/data/devblog.sqlite3")[0])
        self.assertEqual(404, self.request("/%2e%2e/server.py")[0])
        self.assertEqual(405, self.request("/api/subscribe")[0])

    def test_head(self):
        status, headers, body = self.request("/", method="HEAD")
        self.assertEqual(status, 200)
        self.assertGreater(int(headers["Content-Length"]), 0)
        self.assertEqual(body, b"")


if __name__ == "__main__":
    unittest.main()
