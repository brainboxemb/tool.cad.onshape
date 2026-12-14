import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
import oauth_login as auth


class OAuthTests(unittest.TestCase):
    def test_authorize(self):
        url = urlsplit(auth.authorization_url("test&client", "nonce"))
        self.assertEqual(url.netloc, "oauth.onshape.com")
        self.assertEqual(parse_qs(url.query), {
            "response_type": ["code"], "client_id": ["test&client"],
            "redirect_uri": [auth.REDIRECT], "state": ["nonce"]})

    def test_callback(self):
        self.assertEqual(auth.callback_code("/?state=nonce&code=abc%2Bdef", "nonce"), "abc+def")
        for path in ("/?state=wrong&code=x", "/?code=x", "/?state=nonce&code=x&code=y",
                     "/bad?state=nonce&code=x", "/?state=nonce&error=access_denied",
                     "/?state=nonce&code=", "/?state=nonce&state=nonce&code=x"):
            with self.subTest(path=path), self.assertRaises(auth.LoginError):
                auth.callback_code(path, "nonce")

    def test_token_exchange(self):
        with patch.object(auth, "build_opener") as opener:
            resp = opener.return_value.open.return_value.__enter__.return_value
            resp.read.return_value = json.dumps({"access_token": "a", "refresh_token": "r",
                                                  "token_type": "Bearer", "expires_in": 3600}).encode()
            self.assertEqual(auth.refresh("id", "secret", "old")["refresh_token"], "r")
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, auth.TOKEN)
            self.assertEqual(parse_qs(request.data.decode()), {
                "client_id": ["id"], "client_secret": ["secret"], "grant_type": ["refresh_token"], "refresh_token": ["old"]})
            resp.read.return_value = b'{"access_token":"a"}'
            with self.assertRaises(auth.LoginError):
                auth.refresh("id", "secret", "old")

    @unittest.skipUnless(os.name == "nt", "Windows DPAPI")
    def test_windows_vault(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "oauth.dpapi"
            auth.save_grant(path, "client", "dummy-secret", {"refresh_token": "dummy-refresh"})
            self.assertNotIn(b"dummy-secret", path.read_bytes())
            self.assertNotIn(b"dummy-refresh", path.read_bytes())
            self.assertEqual(auth.load_grant(path), {"client_id": "client", "client_secret": "dummy-secret", "refresh_token": "dummy-refresh"})
            auth.save_grant(path, "client", "dummy-secret", {"refresh_token": "new-refresh"})
            self.assertEqual(auth.load_grant(path)["refresh_token"], "new-refresh")
