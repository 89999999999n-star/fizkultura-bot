"""HTTPS invoice endpoint for KIRSANOV.GYM MOTION.
Import router in your PRIVATE deployed FastAPI process:
    from platinum.motion_api import router as motion_router
    app.include_router(motion_router)
Only turn on after deploying the SAME SQLite file used by the bot handlers.
"""
import asyncio
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from platinum.motion_payments import Orders, verify_init_data

router=APIRouter(prefix="/api/motion")

class InvoiceRequest(BaseModel):
    init_data: str
    accepted_terms: bool = False

def call_telegram_api(token, method, payload):
    req=Request("https://api.telegram.org/bot"+token+"/"+method,
        json.dumps(payload).encode("utf-8"),{"Content-Type":"application/json"},method="POST")
    with urlopen(req, timeout=12) as res:
        data=json.load(res)
    if not data.get("ok"):
        raise RuntimeError("Telegram API rejected request")
    return data["result"]

@router.post("/invoice")
async def invoice(request: InvoiceRequest):
    if os.getenv("MOTION_CHECKOUT_ENABLED")!="1":
        raise HTTPException(503,"Checkout not enabled")
    token=os.getenv("BOT_TOKEN","")
    db_path=os.getenv("MOTION_SQLITE_PATH","")
    zip_path=os.getenv("MOTION_PRIVATE_ZIP","")
    price=os.getenv("MOTION_PRICE_STARS","")
    if not (token and db_path and zip_path and price and request.accepted_terms):
        raise HTTPException(503,"Checkout not configured")
    if not Path(zip_path).is_file() or Path(zip_path).stat().st_size==0:
        raise HTTPException(503,"Pack unavailable")
    try:
        stars=int(price)
        if not 1<=stars<=10000:
            raise ValueError("Invalid Stars price")
        user_id=verify_init_data(request.init_data,token)
    except ValueError:
        raise HTTPException(401,"Invalid Telegram session or checkout configuration")
    payload=Orders(db_path).new(user_id,stars)
    try:
        link=await asyncio.to_thread(call_telegram_api,token,"createInvoiceLink",{
            "title":"KIRSANOV.GYM MOTION — 8 GIF",
            "description":"Восемь прозрачных GIF с пульсацией мышц: 4 стиля, бицепс и трицепс.",
            "payload":payload,
            "currency":"XTR",
            "prices":[{"label":"MOTION Pack · 8 GIF","amount":stars}],
        })
    except Exception:
        raise HTTPException(502,"Invoice could not be created")
    return {"invoice_link":link,"currency":"XTR","stars":stars}
