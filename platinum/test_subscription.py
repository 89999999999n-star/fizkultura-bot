"""Offline signature checks for the subscription verification gate.

Run after installing requirements in a Python environment:
    python -m unittest platinum.test_subscription
"""
import hashlib
import hmac
import json
import time
import unittest
from urllib.parse import urlencode

from fastapi import HTTPException

from platinum.server import verify_telegram_init_data

TOKEN = "123456:example-test-token-only"


def signed_init_data(user_id=101, age=0):
    data = {"auth_date": str(int(time.time()) - age), "user": json.dumps({"id": user_id}, separators=(",", ":"))}
    check = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    key = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


class SignatureTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(verify_telegram_init_data(signed_init_data(), TOKEN), 101)

    def test_tampered_user(self):
        data = signed_init_data().replace("%22id%22%3A101", "%22id%22%3A102")
        with self.assertRaises(HTTPException):
            verify_telegram_init_data(data, TOKEN)

    def test_old(self):
        with self.assertRaises(HTTPException):
            verify_telegram_init_data(signed_init_data(age=7200), TOKEN)

    def test_duplicate_keys(self):
        with self.assertRaises(HTTPException):
            verify_telegram_init_data(signed_init_data() + "&auth_date=111", TOKEN)

    def test_wrong_token(self):
        with self.assertRaises(HTTPException):
            verify_telegram_init_data(signed_init_data(), TOKEN + "wrong")


if __name__ == "__main__":
    unittest.main()
