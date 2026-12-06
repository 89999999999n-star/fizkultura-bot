"""Telegram Mini App membership gate for a future free-workout release.

Requires a deployed HTTPS FastAPI service, BOT_TOKEN environment variable,
and bot administrator permissions in @FIZKYLTYRA11.
No secrets are committed to the repository.
"""
import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from telegram import Bot

app = FastAPI(title="PLATINUM membership API")

# Allow only the actual GitHub Pages origin, never an arbitrary third-party site.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://89999999999n-star.github.io"],
    allow_credentials=False,
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


class SubscriptionRequest(BaseModel):
    init_data: str = Field(min_length=1, max_length=16384)


def verify_telegram_init_data(init_data: str, bot_token: str, max_age: int = 3600) -> int:
    """Verify signed Telegram WebApp initData before using a Telegram identity."""
    try:
        pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
        data = dict(pairs)
        if len(pairs) != len(data):
            raise ValueError("Duplicate initData keys")
        received_hash = data.pop("hash")
        auth_date = int(data["auth_date"])
        user = json.loads(data["user"])
        user_id = int(user["id"])
    except (KeyError, ValueError, TypeError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail="Invalid Telegram authentication data")
    if len(received_hash) != 64:
        raise HTTPException(status_code=401, detail="Invalid Telegram signature")
    now = int(time.time())
    if not (0 <= now - auth_date <= max_age):
        raise HTTPException(status_code=401, detail="Telegram authentication expired")
    check = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    signature = hmac.new(key, check.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, received_hash):
        raise HTTPException(status_code=401, detail="Telegram signature mismatch")
    if user_id <= 0:
        raise HTTPException(status_code=401, detail="Invalid Telegram user")
    return user_id


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/check-subscription")
async def check_subscription_api(request: SubscriptionRequest):
    token = os.environ.get("BOT_TOKEN", "").strip()
    if not token:
        raise HTTPException(status_code=503, detail="Subscription service not configured")
    user_id = verify_telegram_init_data(request.init_data, token)
    try:
        async with Bot(token=token) as bot:
            member = await bot.get_chat_member("@FIZKYLTYRA11", user_id)
        subscribed = member.status in ("creator", "administrator", "member") or (
            member.status == "restricted" and bool(getattr(member, "is_member", False))
        )
    except Exception:
        raise HTTPException(status_code=503, detail="Subscription verification unavailable")
    return {"subscribed": subscribed}
