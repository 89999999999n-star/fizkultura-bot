# PLATINUM: Instagram -> Mini App -> Free Workout

**Current public URLs**
- Mini App: https://89999999999n-star.github.io/fizkultura-bot/platinum/catalog.html
- Bot: https://t.me/FIZKYLTYRABOT
- Channel: https://t.me/FIZKYLTYRA11

## Required before release
1. Confirm BotFather's Main Mini App settings. A link `https://t.me/FIZKYLTYRABOT?startapp` opens directly only if Main Mini App configured. Test in Instagram on iPhone.
2. Deploy `platinum/server.py` on HTTPS host with `BOT_TOKEN` set securely. Never put BOT_TOKEN into GitHub Pages JavaScript. Bot must be administrator of channel @FIZKYLTYRA11; test bot permission and privacy.
3. Add a validated, safe integration of `Telegram.WebApp.initData` from client to backend; do not rely on `initDataUnsafe` as proof of identity.
4. Only after backend verifies the user and channel membership should server release protected video or short-lived access URL. Static public Pages URL is not access control.
5. Produce greeting video and free 7-8 minute training; add translations and handoff to PLATINUM PRO.
6. Implement rate limiting, detailed error messages for denied vs unavailable, monitoring, privacy notice, and full test (subscriber, non-subscriber, opened outside Telegram, expired initData).
7. Test links /start, Main Mini App deep link and @FIZKYLTYRABOT bot before changing Instagram link.

This is a **prototype branch**, not deployment. No payment, video access or automatic subscriber gate is currently active.

The reviewed stand-alone funnel page is `platinum/funnel-test.html`. Does not change the live catalog or BotFather.
