# استقرار سـوپـر جـینکـس روی Railway

این راهنما برای ساخت Service از مخزن GitHub با Dockerfile نوشته شده است. برنامه یک سرویس FastAPI است و برای ماندگاری اطلاعات باید یک Volume واقعی به آن متصل شود.

## ساخت سرویس

۱. در Railway یک Project بسازید و گزینهٔ Deploy from GitHub Repo را انتخاب کنید.
۲. مخزن سـوپـر جـینکـس را وصل کنید.
۳. در Service → Settings → Build، Builder را روی **Dockerfile** بگذارید.
۴. دستور شروع سرویس را روی مقدار زیر بگذارید:

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

Dockerfile پروژه نیز همین دستور را با پورت پیش‌فرض محلی `8000` اجرا می‌کند؛ در Railway مقدار `PORT` از محیط اجرا خوانده می‌شود.

## تنظیمات پایدار

۱. در بخش Storage یک Volume به همین Service وصل کنید.
۲. Mount Path را دقیقاً `/data` بگذارید.
۳. در Service → Variables این متغیرها را اضافه کنید:

| متغیر | مقدار |
|---|---|
| `ADMIN_USERNAME` | نام کاربری اختصاصی مدیر |
| `ADMIN_PASSWORD` | رمز قوی و یکتا |
| `SECRET_KEY` | مقدار تصادفی بلند و ثابت |
| `DATA_DIR` | `/data` |
| `ENABLE_XHTTP_QUICK_CREATE` | `false` تا زمان آزمون مستقل XHTTP |

Railway برای Volume متصل‌شده، متغیر `RAILWAY_VOLUME_MOUNT_PATH` را نیز فراهم می‌کند. با این حال `DATA_DIR=/data` را صریح تنظیم کنید تا مسیر ذخیره‌سازی برنامه روشن باشد. اطلاعات مهم را در فایل‌سیستم موقت کانتینر ذخیره نکنید.

## Healthcheck و دامنه

در Service → Settings → Deploy مقدار Healthcheck Path را `/health` قرار دهید. سپس در بخش Networking یک دامنه بسازید یا دامنهٔ شخصی خود را متصل کنید. بعد از Deploy این مسیرها را بررسی کنید:

- `/health` برای سلامت فرایند
- `/login` برای صفحهٔ ورود
- `/dashboard` پس از ورود مدیر
- `/p/{uuid_key}` برای صفحهٔ عمومی اشتراک

پاسخ موفق Healthcheck تنها زنده‌بودن برنامه را نشان می‌دهد و به‌تنهایی عملکرد هر مسیر انتقال یا کلاینت را تضمین نمی‌کند.

## نکتهٔ مهم دربارهٔ فایل‌های پیکربندی Railway

طبق مستندات رسمی Railway، روش قدیمی Config as Code با فایل‌های `railway.json` و `railway.toml` منسوخ شده است. سرویس‌های قدیمی که از قبل از این فایل‌ها استفاده می‌کنند تا **۱ دسامبر ۲۰۲۶** آن‌ها را می‌خوانند؛ سرویس‌های جدید نمی‌توانند Config as Code را فعال کنند و پس از تاریخ یادشده فایل‌های قدیمی دیگر خوانده نمی‌شوند. بنابراین برای سرویس جدید، یا استقرار بعد از این تاریخ، مقادیر Builder، Start Command و Healthcheck را در تنظیمات خود Service ثبت کنید. برای مهاجرت سرویس‌های قدیمی، راهنمای رسمی [مهاجرت Config as Code به Infrastructure as Code](https://docs.railway.com/infrastructure-as-code#migrating-from-config-as-code) را ببینید. فایل‌های `railway.json` و `railway.toml` این ZIP فقط برای سازگاری موقت با سرویس‌های قدیمی نگه داشته شده‌اند؛ آن‌ها جایگزین تنظیمات داشبورد سرویس جدید نیستند.

## تعداد Replica و بکاپ

این نسخه وضعیت را در فایل‌های محلی نگه می‌دارد؛ بنابراین با یک Replica شروع کنید. چند Replica را بدون انتقال وضعیت به پایگاه‌دادهٔ اشتراکی و طراحی سازگار با هم‌زمانی فعال نکنید. از Volume بکاپ دوره‌ای بگیرید و بازیابی را جداگانه آزمایش کنید.

## منابع رسمی

- [Config as Code و تاریخ پایان پشتیبانی](https://docs.railway.com/config-as-code) · [Infrastructure as Code](https://docs.railway.com/infrastructure-as-code)
- [Infrastructure as Code در Railway](https://railway.com/guides/railway-infrastructure-as-code)
- [Volumeها](https://docs.railway.com/volumes)
- [متغیرهای Railway](https://docs.railway.com/variables/reference)
