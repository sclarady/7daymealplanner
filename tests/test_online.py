"""Tests for how the program connects to web sites. Nothing here goes online."""
import io
import os
import ssl
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import online
import updates
import web


class OnlineTest(unittest.TestCase):
    def test_windows_checks_certificates_itself(self):
        # A new Windows PC lacks many certificates until Windows is the one asking. Python alone only sees what is there.
        made = []
        fake = types.SimpleNamespace(SSLContext=lambda kind: made.append(kind) or "windows")
        with mock.patch("online.sys", types.SimpleNamespace(platform="win32")), mock.patch.dict(sys.modules, truststore=fake):
            self.assertEqual(online.context(), "windows")
        self.assertEqual(made, [ssl.PROTOCOL_TLS_CLIENT])

    def test_still_secure_without_it(self):
        for system in ("win32", "linux"):
            with mock.patch("online.sys", types.SimpleNamespace(platform=system)), mock.patch.dict(sys.modules, truststore=None):
                found = online.context()
            self.assertEqual(found.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(found.check_hostname)

    def test_everything_online_uses_it(self):
        def reply(data):
            r = mock.MagicMock()
            r.__enter__.return_value.read.return_value = data
            r.__enter__.return_value.headers.get_content_charset.return_value = "utf-8"
            return r
        with mock.patch("online.context", return_value="checked"):
            with mock.patch("urllib.request.urlopen", return_value=reply(b'{"tag_name": "v9.1"}')) as opened:
                self.assertEqual(updates.fetch_latest(), "9.1")
                self.assertEqual(opened.call_args[1]["context"], "checked")
            with mock.patch("urllib.request.urlopen", return_value=reply(b"soup")) as opened:
                self.assertEqual(web.fetch_page("https://example.com/soup"), "soup")
                self.assertEqual(opened.call_args[1]["context"], "checked")


if __name__ == "__main__":
    unittest.main()
