"""Offline tests, no tokens or Telegram API calls."""
import hashlib
import hmac
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode

from platinum.motion_payments import Orders, verify_init_data

TOKEN="123456:example_only"
NOW=1765000000

def auth(user_id=42, now=NOW):
    pairs={"user":json.dumps({"id":user_id},separators=(",",":")),"auth_date":str(now)}
    check="\n".join(f"{k}={v}" for k,v in sorted(pairs.items()))
    key=hmac.new(b"WebAppData",TOKEN.encode(),hashlib.sha256).digest()
    pairs["hash"]=hmac.new(key,check.encode(),hashlib.sha256).hexdigest()
    return urlencode(pairs)

class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.orders=Orders(Path(self.temp.name)/"orders.db")
        self.payload=self.orders.new(42,199)
    def tearDown(self):
        self.temp.cleanup()
    def test_auth(self):
        self.assertEqual(verify_init_data(auth(),TOKEN,now=NOW),42)
    def test_expired(self):
        with self.assertRaises(ValueError):
            verify_init_data(auth(),TOKEN,now=NOW+7200)
    def test_forgery(self):
        with self.assertRaises(ValueError):
            verify_init_data(auth().replace("%2242%22","%2243%22"),TOKEN,now=NOW)
    def test_precheckout(self):
        self.assertTrue(self.orders.valid(self.payload,42,199,"XTR"))
        self.assertFalse(self.orders.valid(self.payload,43,199,"XTR"))
        self.assertFalse(self.orders.valid(self.payload,42,1,"XTR"))
        self.assertFalse(self.orders.valid(self.payload,42,199,"USD"))
    def test_idempotent(self):
        self.assertEqual(self.orders.paid(self.payload,42,199,"XTR","charge1"),"new")
        self.assertEqual(self.orders.paid(self.payload,42,199,"XTR","charge1"),"repeat")
        self.assertEqual(self.orders.paid(self.payload,42,199,"XTR","charge2"),"invalid")
        self.assertIsNotNone(self.orders.undelivered(42))
        self.orders.delivered(self.payload)
        self.assertIsNone(self.orders.undelivered(42))
    def test_duplicate_charge(self):
        second=self.orders.new(42,199)
        self.assertEqual(self.orders.paid(self.payload,42,199,"XTR","charge1"),"new")
        self.assertEqual(self.orders.paid(second,42,199,"XTR","charge1"),"invalid")

if __name__=="__main__":
    unittest.main()
