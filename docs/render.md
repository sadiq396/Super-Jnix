<div dir="rtl">

# راهنمای نصب JinX v1.0 روی Render

[← برگشت به README](../README.md) · [Linux VPS](linux-vps.md) · [Railway](railway.md) · [Cloudflare](cloudflare.md)


> ⚠️ صادقانه: Render برای تست کوتاه‌مدت است، نه کار واقعی. پلن رایگان بعد از بی‌کاری می‌خوابد و دیسک پایدار ندارد؛ با هر دیپلوی، داده‌ها (کاربرها و اشتراک‌ها) ممکن است بپرد. برای استفاده‌ی واقعی [Linux VPS](linux-vps.md) را بگیر.

## قدم‌ها
1. در Render یک **Web Service** از ریپوی GitHub خودت بساز؛ Environment را **Docker** انتخاب کن تا از `Dockerfile` پروژه بیلد شود.
2. پلن را حداقل **Starter** بگیر و اگر می‌خواهی داده بماند، یک **Persistent Disk** وصل کن و Mount Path را `/var/lib/pasarguard` بگذار.
3. متغیرها: `PORT` را Render خودش می‌دهد و JinX همان را می‌خواند؛ `PUBLIC_DOMAIN` را دامنه‌ی Render یا دامنه‌ی خودت بگذار.
4. دیپلوی کن و صبر کن آماده‌سازی تمام شود؛ پنل: `https://YOUR_DOMAIN/dashboard/` — ورود اول `Admin` / `Admin` و **فوری رمز را عوض کن**.
5. دامنه‌ی اختصاصی + Cloudflare جلوی آن: [cloudflare.md](cloudflare.md).

## محدودیت‌ها
- خوابیدن سرویس = قطع شدن همه‌ی کانفیگ‌ها تا بیدار شدن بعدی.
- بدون Persistent Disk هیچ داده‌ای تضمینی نمی‌ماند؛ از بخش «پشتیبان‌گیری» پنل مرتب فایل بگیر.
- قوانین Render درباره‌ی پروکسی/VPN را قبل از استفاده بخوان؛ JinX تضمینی در برابر مسدودی نمی‌دهد.


---

**همکاری سوپر جینکس با محمدصادق افغان** · پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)
</div>
