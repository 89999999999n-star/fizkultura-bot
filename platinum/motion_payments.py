"""KIRSANOV.GYM MOTION — Telegram Stars payment handlers for the EXISTING bot.
Opt-in module: it does nothing until register_handlers() is invoked in the
currently running python-telegram-bot v20+ instance. No separate getUpdates/webhook.
Keep the paid ZIP outside the GitHub Pages/public web directory.
"""
import hashlib
import hmac
import json
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import parse_qsl

SKU = "motion_8_gif_v1"

def verify_init_data(raw, token, max_age=3600, now=None):
    if not raw or len(raw)>16384 or not token:
        raise ValueError("Telegram auth required")
    pairs=parse_qsl(raw,keep_blank_values=True,strict_parsing=True)
    data=dict(pairs)
    if len(pairs)!=len(data) or "hash" not in data:
        raise ValueError("Malformed initData")
    check="\n".join(f"{k}={v}" for k,v in sorted(data.items()) if k != "hash")
    secret=hmac.new(b"WebAppData",token.encode(),hashlib.sha256).digest()
    expect=hmac.new(secret,check.encode(),hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expect,data["hash"]):
        raise ValueError("Invalid signature")
    try:
        user=int(json.loads(data["user"])["id"])
        auth=int(data["auth_date"])
    except (ValueError,TypeError,KeyError) as exc:
        raise ValueError("Invalid identity") from exc
    t=int(time.time() if now is None else now)
    if user<=0 or auth>t+30 or t-auth>max_age:
        raise ValueError("Expired Telegram session")
    return user

class Orders:
    def __init__(self, path):
        self.path=str(path)
        if self.path==":memory:":
            raise ValueError("Persistent database required")
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.db() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS motion_orders(
                payload TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
                sku TEXT NOT NULL, stars INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                charge_id TEXT UNIQUE, created_at INTEGER NOT NULL,
                delivered_at INTEGER)""")

    def db(self):
        c=sqlite3.connect(self.path,timeout=15)
        c.row_factory=sqlite3.Row
        return c

    def new(self, user_id, stars):
        if user_id<=0 or not 1<=stars<=10000:
            raise ValueError("Invalid price or user")
        p="motion1_"+secrets.token_urlsafe(18)
        with self.db() as c:
            c.execute("INSERT INTO motion_orders(payload,user_id,sku,stars,created_at) VALUES (?,?,?,?,?)",
                (p,user_id,SKU,stars,int(time.time())))
        return p

    def valid(self, payload, user_id, amount, currency):
        if currency!="XTR" or not isinstance(amount,int):
            return False
        with self.db() as c:
            r=c.execute("SELECT * FROM motion_orders WHERE payload=?",(payload,)).fetchone()
        return bool(r and r["user_id"]==user_id and r["stars"]==amount
                    and r["sku"]==SKU and r["status"]=="pending")

    def paid(self, payload, user_id, amount, currency, charge_id):
        if currency!="XTR" or not isinstance(amount,int) or not charge_id:
            return "invalid"
        with self.db() as c:
            c.execute("BEGIN IMMEDIATE")
            r=c.execute("SELECT * FROM motion_orders WHERE payload=?",(payload,)).fetchone()
            if not r or r["user_id"]!=user_id or r["stars"]!=amount or r["sku"]!=SKU:
                return "invalid"
            if r["charge_id"]==charge_id and r["status"] in ("paid","delivered"):
                return "repeat"
            if r["status"]!="pending":
                return "invalid"
            try:
                c.execute("UPDATE motion_orders SET status='paid',charge_id=? WHERE payload=?",
                    (charge_id,payload))
            except sqlite3.IntegrityError:
                return "invalid"
        return "new"

    def undelivered(self, user_id, payload=None):
        with self.db() as c:
            if payload:
                return c.execute("SELECT * FROM motion_orders WHERE user_id=? AND payload=? AND status='paid'",
                    (user_id,payload)).fetchone()
            return c.execute("SELECT * FROM motion_orders WHERE user_id=? AND status='paid' ORDER BY created_at LIMIT 1",
                (user_id,)).fetchone()

    def purchased(self, user_id):
        """One confirmed purchase entitles its owner to request re-delivery."""
        with self.db() as c:
            return c.execute("SELECT * FROM motion_orders WHERE user_id=? AND status IN ('paid','delivered') ORDER BY created_at DESC LIMIT 1",
                (user_id,)).fetchone()

    def delivered(self, payload):
        with self.db() as c:
            c.execute("UPDATE motion_orders SET status='delivered',delivered_at=? WHERE payload=? AND status='paid'",
                (int(time.time()),payload))

async def send_private_pack(bot,orders,user_id,zip_path,payload=None,allow_redelivery=False):
    order=orders.undelivered(user_id,payload)
    if not order and allow_redelivery and not payload:
        order=orders.purchased(user_id)
    if not order:
        return False
    file=Path(zip_path).expanduser().resolve()
    if not file.is_file() or file.suffix.lower()!=".zip" or not file.stat().st_size:
        raise FileNotFoundError("Paid ZIP unavailable")
    with file.open("rb") as source:
        await bot.send_document(chat_id=user_id,document=source,
            filename="KIRSANOV_GYM_MOTION_8_GIFS.zip",
            caption="KIRSANOV.GYM MOTION — ваши 8 GIF. Спасибо за покупку!")
    orders.delivered(order["payload"])
    return True

def register_handlers(app,orders,zip_path,support_contact):
    """Call from existing python-telegram-bot application before catch-all handlers."""
    from telegram.ext import CommandHandler,MessageHandler,PreCheckoutQueryHandler,filters

    async def precheckout(update,ctx):
        q=update.pre_checkout_query
        ok=orders.valid(q.invoice_payload,q.from_user.id,q.total_amount,q.currency)
        await q.answer(ok=ok,error_message=None if ok else "Заказ уже оплачен или недоступен. Создайте новый.")

    async def successful(update,ctx):
        p=update.effective_message.successful_payment
        uid=update.effective_user.id
        result=orders.paid(p.invoice_payload,uid,p.total_amount,p.currency,p.telegram_payment_charge_id)
        if result=="invalid":
            await update.effective_message.reply_text("Платёж требует проверки: /paysupport")
        elif result=="new":
            try:
                await send_private_pack(ctx.bot,orders,uid,zip_path,p.invoice_payload)
            except Exception:
                await update.effective_message.reply_text("Платёж принят, но файл пока не отправлен. /getpack или /paysupport")

    async def getpack(update,ctx):
        try:
            ok=await send_private_pack(ctx.bot,orders,update.effective_user.id,zip_path,allow_redelivery=True)
            await update.message.reply_text("Файл отправлен." if ok else "Оплаченных заказов пока нет. /paysupport")
        except Exception:
            await update.message.reply_text("Ошибка отправки. /paysupport")

    async def paysupport(update,ctx):
        await update.message.reply_text("Поддержка по оплате: "+support_contact)

    async def terms(update,ctx):
        await update.message.reply_text("Условия покупки KIRSANOV.GYM MOTION: https://89999999999n-star.github.io/fizkultura-bot/platinum/motion-terms.html (черновик, покупки пока выключены).")

    app.add_handler(PreCheckoutQueryHandler(precheckout),group=-1)
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT,successful),group=-1)
    app.add_handler(CommandHandler("getpack",getpack),group=-1)
    app.add_handler(CommandHandler("paysupport",paysupport),group=-1)
    app.add_handler(CommandHandler("support",paysupport),group=-1)
    app.add_handler(CommandHandler("terms",terms),group=-1)
