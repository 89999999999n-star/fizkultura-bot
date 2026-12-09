# KIRSANOV.GYM MOTION — Telegram Stars integration (staging)

This directory contains an **opt-in backend**, not a deployed payment service. It must not be enabled until the source GIFs have passed human anatomical QA.

## Current infrastructure (verified from repository)
- Public Mini App: `platinum/catalog.html` on GitHub Pages.
- Existing separate FastAPI draft: `platinum/server.py` with /api/health and a **503** subscription endpoint; deploying this file is NOT evidenced.
- From the earlier deployment setup: VDSina VPS, systemd service `fizkultura-bot.service`, working entrypoint `/root/bot_platinum.py`, Python `/root/bot-venv/bin/python`, private environment file `/root/bot.env`. **These are historical settings, not freshly verified live state.** The actual running entrypoint is not in this GitHub repository. Inspect the VPS service before integration; do not start a second polling bot using the same token.
- Checkout is **OFF** by default and only turns on when the private server sets `MOTION_CHECKOUT_ENABLED=1`.
- Full GIF assets must never be committed to public `platinum/`, raw.githubusercontent.com, or GitHub Pages.

## How payment flow should work
1. The buyer opens the **real Telegram Mini App**; browser sends `Telegram.WebApp.initData` to your HTTPS checkout endpoint. Never trust `initDataUnsafe` for identity.
2. Private backend verifies Telegram HMAC signature and `auth_date`, chooses server-side SKU and Stars price, writes a unique payment payload to persistent SQLite, calls Bot API `createInvoiceLink` with `currency=XTR`.
3. Mini App invokes `Telegram.WebApp.openInvoice(link)`.
4. The **already-running** bot receives `pre_checkout_query`, confirms the payload, Telegram user ID, amount and `XTR` currency within 10 seconds.
5. The bot receives `successful_payment`, stores `telegram_payment_charge_id` exactly once, sends the **private** full ZIP through Bot API to that payer's Telegram chat, then marks delivered.
6. If file delivery fails, paid state remains in SQLite; `/getpack` can retry. Use backups and an operational replay/reconciliation process. Never deliver based solely on a client-reported invoice status.

## Safe deployment (only after quality checks)
- [ ] Correct anatomy in all 8 GIF; QA against reference at frames 0, 12, 60, 119. Preserve alpha and 5-second looping. Confirm on iPhone / CapCut.
- [ ] Package **approved** ZIP, store in server private directory (not web-accessible).
- [ ] Ensure bot has a real, reachable user support contact and `/paysupport` + `/support`, and published, product-specific Terms & refund policy with user acceptance.
- [ ] Use Telegram account 2FA, secure bot token as environment variable; do not send token into chats or commit it to GitHub.
- [ ] Deploy one persistent SQLite database (with backups) shared by checkout API + existing Telegram bot, and private ZIP readable by the bot.
- [ ] Register `platinum.motion_payments.register_handlers(existing_app, Orders(db_path), private_zip_path, support_contact)` in existing bot **before catch-all handlers**. Do not run `run_polling()` twice.
- [ ] Mount `platinum.motion_api.router` in the private FastAPI service; expose behind HTTPS and configure narrow CORS for `https://89999999999n-star.github.io` if API is on another origin, with explicit policy and trusted proxy. Ensure `BOT_TOKEN`, `MOTION_SQLITE_PATH`, `MOTION_PRIVATE_ZIP`, and `MOTION_PRICE_STARS` are set privately.
- [ ] Connect storefront to HTTPS checkout endpoint only after above steps; ensure terms acceptance and disabled buy control when backend unavailable. Avoid enabling a buy button on GitHub Pages before payment backend works.
- [ ] Test invoice creation, precheckout, successful/failed/cancelled purchase, duplicate delivery, bot restart, Telegram account switch, support, refund, repeat download and server downtime **with controlled test users and no real customer funds**.
- [ ] Set `MOTION_CHECKOUT_ENABLED=1` privately only after all of the above is verified.

## Test command
```bash
python -m unittest discover -s tests -p 'test_motion_payments.py' -v
```

## Source material
- Telegram Stars for digital goods: https://core.telegram.org/bots/payments-stars
- Telegram bot payments: https://core.telegram.org/bots/payments
- Telegram Mini App signed authentication: https://core.telegram.org/bots/webapps

## Outstanding blocker
The bot host is historically VDSina with `fizkultura-bot.service`, but this connector cannot inspect its live process, contents, secrets, or service health. The owner must open VDSina's server console (or SSH from their own trusted computer) and inspect `systemctl status fizkultura-bot.service` and the actual `ExecStart`, then deploy from there. Never ask them to paste `/root/bot.env`, the BOT_TOKEN, recovery codes or an SSH private key. Do not assume `platinum/server.py` is actually deployed.

