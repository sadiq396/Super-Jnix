# استفاده از Cloudflare در کنار سـوپـر جـینکـس

<sup>[بازگشت به فهرست استقرار](DEPLOYMENT.md) · [راهنمای رسمی WebSocket](https://developers.cloudflare.com/network/websockets/)</sup>

برای نسخهٔ فعلی سـوپـر جـینکـس، روش عملی Cloudflare این است که **DNS و در صورت نیاز پراکسی WebSocket را جلوی VPS** قرار دهید. خود هستهٔ FastAPI/Uvicorn و Relay برنامه را با همان کد فعلی مستقیماً روی Cloudflare Workers منتشر نکنید.

## ۱. آماده‌کردن VPS

۱. ابتدا سـوپـر جـینکـس را روی VPS لینوکس طبق [راهنمای VPS](GUIDE_VPS.md) اجرا کنید.
۲. برای دامنهٔ اصلی یا زیردامنه یک TLS معتبر روی مبدأ (Origin) تنظیم کنید.
۳. اتصال مستقیم به VPS را روی `https://دامنه/health` و یک کلاینت واقعی آزمایش کنید.

## ۲. افزودن دامنه به Cloudflare

۱. وارد Cloudflare Dashboard شوید و **Add a site** را انتخاب کنید.
۲. دامنهٔ خود را وارد کنید و Nameserverهای ارائه‌شده را در Registrar دامنه ثبت کنید.
۳. صبر کنید تا وضعیت Zone فعال شود.
۴. در DNS یک رکورد `A` برای زیردامنهٔ دلخواه بسازید و IP عمومی VPS را وارد کنید.
۵. ابتدا رکورد را در حالت **DNS only** آزمایش کنید. پس از موفقیت مستقیم، می‌توانید Proxy را جداگانه فعال و دوباره آزمایش کنید.

## ۳. فعال‌کردن WebSocket Proxy

۱. در Cloudflare Dashboard وارد **Network** شوید.
۲. گزینهٔ **WebSockets** را روشن کنید.
۳. مطمئن شوید DNS دامنه به IP صحیح VPS اشاره می‌کند.
۴. در کلاینت از `wss://`، دامنهٔ درست و مسیر WebSocket ساخته‌شده توسط پنل استفاده کنید.
۵. اگر اتصال پس از فعال‌شدن Proxy خراب شد، موقتاً DNS-only کنید تا مشکل از مبدأ، TLS، DNS یا Proxy تفکیک شود.

Cloudflare برای WebSocketهای Proxied پشتیبانی رسمی دارد؛ بااین‌حال WAF و Ruleهای ورودی می‌توانند درخواست اولیهٔ Upgrade را تحت تأثیر قرار دهند. برای تست از Ruleهای محدودکنندهٔ نامطمئن استفاده نکنید.

## ۴. SSL/TLS

- در Cloudflare بخش SSL/TLS را باز کنید.
- برای مبدأ VPS گواهی معتبر نصب کنید و در حالت مناسب، معمولاً **Full (strict)**، ارتباط HTTPS را برقرار کنید.
- از حالت Flexible برای این معماری استفاده نکنید؛ TLS باید تا مبدأ نیز درست پیکربندی شود.
- پس از هر تغییر، `/health` و WebSocket واقعی را آزمایش کنید.

## ۵. آیا می‌توان همین مخزن را مستقیم روی Workers اجرا کرد؟

**خیر، با تنظیم فعلی مخزن نه.** Cloudflare Python Workers برای FastAPI راهنما دارد و Workers API جداگانه‌ای برای TCP خروجی ارائه می‌کند؛ اما این کد فعلی با Uvicorn/ASGI معمولی، `asyncio.open_connection`، سوکت‌های سیستم‌عامل و ذخیره‌سازی فایل محلی کار می‌کند. برای اجرای مستقیم روی Workers باید Runtime/Adapter مخصوص Workers، مسیر شبکهٔ سازگار، ذخیره‌سازی خارجی و تمام مسیرهای WebSocket/TCP بازنویسی و سپس تست شوند. وجود API مشابه به معنی سازگاری بدون تغییر نیست.

## ۶. کاربردهای مناسب Cloudflare

- مدیریت DNS دامنهٔ VPS.
- Proxy کردن HTTP و WebSocket روی پورت و مسیر پشتیبانی‌شده.
- ارائهٔ صفحهٔ ثابت معرفی و مستندات.
- خدمات جداگانهٔ Workers برای قابلیت‌های HTTP، پس از پیاده‌سازی مستقل.

## منابع رسمی

- [WebSocket Proxy در Cloudflare](https://developers.cloudflare.com/network/websockets/)
- [FastAPI در Python Workers](https://developers.cloudflare.com/workers/languages/python/packages/fastapi/)
- [TCP Sockets در Workers](https://developers.cloudflare.com/workers/runtime-apis/tcp-sockets/)
