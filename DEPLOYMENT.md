# راهنمای استقرار سـوپـر جـینکـس

برای هر محیط راهنمای مستقل، مرحله‌به‌مرحله و فارسی آماده شده است. همهٔ فایل‌ها در ریشهٔ پروژه قرار دارند؛ پوشهٔ تو‌در‌تو برای مستندات لازم نیست.

## انتخاب محیط مناسب

| محیط | کاربرد واقعی در این نسخه | نکتهٔ مهم |
|---|---|---|
| VPS / سرور اختصاصی Linux | گزینهٔ اصلی برای پنل و رلهٔ VLESS/WS | کنترل کامل‌تر روی فرایند دائمی، فایروال، TCP خروجی و ذخیره‌سازی |
| Render | اجرای پنل FastAPI و WebSocket | پلن رایگان می‌خوابد و دیسک پایدار ندارد؛ تونل واقعی باید جداگانه آزمایش شود |
| Railway | اجرای پنل/سرویس FastAPI با Volume | برای فایل وضعیت یک Volume واقعی روی `/data` و در نسخهٔ فعلی یک Replica در نظر بگیرید |
| Shiprr.app | آزمایش استقرار سورس FastAPI | دیسک پایدار و Dockerfile سفارشی ندارد؛ تونل کامل تأیید نشده است |
| Cloudflare | DNS و Proxy برای دامنهٔ VPS، شامل WebSocket Proxied | اجرای مستقیم همین برنامه روی Workers بدون بازنویسی پشتیبانی نمی‌شود |
| هاست اشتراکی | سایت ثابت یا پنل، فقط در صورت پشتیبانی واقعی میزبان | ASGI دائمی، WebSocket، TCP خروجی و دادهٔ پایدار باید صریحاً پشتیبانی شوند |

**توصیه:** اگر هدفت اجرای واقعی و پایدار تونل است، VPS لینوکس را مبنا قرار بده. پشتیبانی یک پلتفرم از پنل وب را با پشتیبانی از رلهٔ کامل VLESS یکی ندان.

## راهنمای کامل هر محیط

۰. [AWS EC2 و Ubuntu](GUIDE_AWS_EC2.md) — ساخت Instance، Security Group، IP ثابت، systemd، HTTPS و بکاپ.

۱. [نصب روی VPS و سرور اختصاصی Linux](GUIDE_VPS.md) — ساخت کاربر سرویس، Python، systemd، HTTPS، فایروال، آزمون و به‌روزرسانی.
۲. [استقرار روی Render](GUIDE_RENDER.md) — اتصال GitHub، Build/Start، Environment، دامنه، WebSocket و محدودیت ذخیره‌سازی.
۳. [استقرار روی Railway](GUIDE_RAILWAY.md) — Deploy از GitHub، دستور اجرا، Volume، Variables، دامنه و Backup.
۴. [استقرار روی Shiprr.app](GUIDE_SHIPRR.md) — ساخت App، تنظیم Python/FastAPI، منابع، دامنه و محدودیت‌های ذخیره‌سازی/شبکه.
۵. [استفاده از Cloudflare](GUIDE_CLOUDFLARE.md) — DNS، Proxy، WebSocket، TLS و مرز Workers.
۶. [هاست اشتراکی](GUIDE_SHARED_HOSTING.md) — چک‌لیست سازگاری و آزمایش پیش از خرید.

## مراحل مشترک پس از استقرار

۱. متغیرهای محرمانه را در داشبورد میزبان یا فایل امن سرور تنظیم کنید.
۲. مسیر ذخیره‌سازی را کنترل کنید؛ فقط Volume یا پایگاه دادهٔ واقعی پایدار محسوب می‌شود.
۳. `/health` و `/login` را بررسی کنید.
۴. با یک کلاینت واقعی VLESS/WS اتصال برقرار کنید.
۵. داده منتقل کنید و شمارنده‌های Relay را مشاهده کنید.
۶. Restart/Deploy را انجام دهید و اتصال مجدد و ماندگاری داده را دوباره بیازمایید.

## منابع رسمی

- [Render Web Services](https://render.com/docs/web-services) · [Render WebSocket](https://render.com/docs/websocket) · [محدودیت Free](https://render.com/docs/free)
- [Railway FastAPI](https://docs.railway.com/guides/fastapi) · [Railway Volumes](https://docs.railway.com/volumes)
- [Shiprr Deploy](https://shiprr.app/docs/deploy) · [Shiprr Limits](https://shiprr.app/docs/limits) · [Shiprr Supported Apps](https://shiprr.app/supported-apps)
- [Cloudflare WebSockets](https://developers.cloudflare.com/network/websockets/) · [Cloudflare Workers TCP sockets](https://developers.cloudflare.com/workers/runtime-apis/tcp-sockets/)
