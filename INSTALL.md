# راهنمای نصب سـوپـر جـینکـس

این فایل نصب عمومی را پوشش می‌دهد. برای استقرار روی میزبان مشخص، به [فهرست راهنمای پلتفرم‌ها](DEPLOYMENT.md) بروید.

## ۱. پیش‌نیازها

- Python نسخهٔ ۳.۱۱
- دسترسی ترمینال و امکان نصب بسته‌های Python
- برای استفادهٔ عمومی از تونل: VPS یا سرور اختصاصی Linux با دسترسی ورودی WebSocket و دسترسی TCP خروجی
- دامنه و TLS برای انتشار عمومی توصیه می‌شود.

## ۲. دریافت پروژه

```bash
git clone https://github.com/OWNER/REPOSITORY.git
cd REPOSITORY
# OWNER/REPOSITORY را با آدرس مخزن GitHub خودت جایگزین کن.
```

اگر مخزن خصوصی است، ابتدا دسترسی GitHub را برقرار کنید. می‌توانید از بخش Code در GitHub نیز فایل ZIP را دریافت و استخراج کنید.

## ۳. ساخت محیط Python و نصب وابستگی‌ها در Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

در توزیع‌هایی که دستور `python3.11` موجود نیست، ابتدا Python 3.11 را از مخزن معتبر همان توزیع یا روش مورد تأیید سیستم نصب کنید.

## ۴. تنظیم رمزها و کلیدها — پیش از اولین اجرا

```bash
# پیش‌فرض نصب تازه: Admin / Admin؛ برای استقرار عمومی، مقادیر امن و اختصاصی قرار دهید.
export ADMIN_USERNAME='Admin'
export ADMIN_PASSWORD='Admin'  # پیش‌فرض ورود اولیه؛ پس از ورود عوض کنید
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
```

**ورود پیش‌فرض:** در نصب تازه، اگر `ADMIN_USERNAME` و `ADMIN_PASSWORD` را تنظیم نکنید، نام کاربری و رمز هر دو `Admin` هستند. این حساب فقط برای ورود اولیه است؛ بلافاصله رمز و در صورت نیاز نام کاربری را تغییر دهید و هرگز سرویس عمومی را با `Admin / Admin` منتشر نکنید. مقادیر اختصاصی را در GitHub Commit نکنید؛ در سرور یا میزبان از متغیرهای محیطی امن یا بخش Secrets استفاده کنید. اگر فایل وضعیت قبلی وجود داشته باشد، اعتبارنامهٔ ذخیره‌شدهٔ قبلی حفظ می‌شود.

برای تنظیم متغیرها در فایل محلی می‌توانید از `.env.example` به‌عنوان الگو استفاده کنید، اما پروژه به‌طور خودکار فایل `.env` را بارگذاری نمی‌کند. متغیرها باید در محیط فرایند صادر شوند یا توسط میزبان تزریق شوند.

## ۵. اجرای محلی

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

نشانی‌ها:

- صفحهٔ ورود: <http://127.0.0.1:8000/login>
- سلامت سرویس: <http://127.0.0.1:8000/health>
- سنجش RTT پنل: <http://127.0.0.1:8000/api/ping>

`/api/ping` زمان رفت‌وبرگشت HTTP مرورگر تا پنل را می‌سنجد؛ پینگ داخل تونل VPN نیست.

## ۶. اجرای آزمایشی روی Windows و macOS

این مراحل برای توسعه و آزمایش رابط پنل هستند؛ برای اجرای عمومی و پایدار رلهٔ VPN، VPS لینوکس پیشنهاد می‌شود.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
$env:ADMIN_USERNAME='Admin'
$env:ADMIN_PASSWORD='Admin'  # پیش‌فرض ورود اولیه؛ پس از ورود عوض کنید
$env:SECRET_KEY=(python -c "import secrets; print(secrets.token_urlsafe(48))")
uvicorn main:app --host 127.0.0.1 --port 8000
```

اگر PowerShell اجرای اسکریپت فعال‌سازی را مسدود کرد، راهنمای رسمی PowerShell را بررسی کنید یا از محیط مجاز سازمانی خود استفاده کنید؛ سیاست امنیتی سیستم را بدون آگاهی تغییر ندهید.

### macOS

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
# پیش‌فرض نصب تازه: Admin / Admin؛ برای استقرار عمومی، مقادیر امن و اختصاصی قرار دهید.
export ADMIN_USERNAME='Admin'
export ADMIN_PASSWORD='Admin'  # پیش‌فرض ورود اولیه؛ پس از ورود عوض کنید
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
uvicorn main:app --host 127.0.0.1 --port 8000
```

## ۷. اجرا با Docker

ابتدا Docker Engine یا Docker Desktop را نصب و اجرا کنید. سپس در ریشهٔ پروژه:

```bash
docker build -t super-jinx:1.0.0 .
mkdir -p data
# Admin/Admin فقط برای ورود اولیه است؛ پیش از انتشار عمومی آن را تغییر دهید.
docker run -d \
  --name super-jinx \
  --restart unless-stopped \
  -p 8000:8000 \
  -v "$(pwd)/data:/data" \
  -e ADMIN_USERNAME='Admin' \
  -e ADMIN_PASSWORD='Admin' \
  -e SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')" \
  -e DATA_DIR='/data' \
  super-jinx:1.0.0
```

روی Windows، دستورهای mount و متغیرهای محیطی را با قالب ترمینال خود تطبیق دهید. فایل حاوی رمز را عمومی یا داخل مخزن Commit نکنید.

## ۸. ذخیره‌سازی پایدار

برنامه وضعیت پنل را در مسیر `DATA_DIR` ذخیره می‌کند. مسیر `/data` فقط زمانی پایدار است که میزبان یک Volume واقعی به همان مسیر Mount کرده باشد.

```bash
export DATA_DIR='/data'
```

صرفاً وجود پوشه یا امکان نوشتن در آن به معنی ماندگاری پس از Restart یا Deploy نیست. برای جزئیات هر سرویس، راهنمای مستقل همان پلتفرم را بخوانید.

## ۹. ساخت گروه اشتراک و کانفیگ

1. وارد `/login` شوید.
2. بخش گروه‌های اشتراک را باز کنید و یک گروه بسازید.
3. حجم، مدت اعتبار و محدودیت IP را مطابق نیاز تعیین کنید.
4. گزینهٔ ساخت سریع به‌صورت پیش‌فرض ۲۰ پروفایل VLESS روی WebSocket/TLS تولید می‌کند.
5. لینک یا QR اشتراک را در یک کلاینت سازگار وارد کنید.

ساخت سریع XHTTP به‌صورت پیش‌فرض خاموش است. متغیر `ENABLE_XHTTP_QUICK_CREATE=true` فقط پس از آزمون واقعی روی میزبان و کلاینت مقصد فعال شود.

## ۱۰. بررسی پس از اجرا

- `/health` باید پاسخ JSON با وضعیت `ok` بدهد.
- `/login` باید صفحهٔ ورود را نشان دهد.
- `/api/ping` باید پاسخ HTTP `204` بدهد.
- پس از اتصال کلاینت واقعی و عبور ترافیک از Relay، شمارنده‌های آپلود/دانلود باید افزایش پیدا کنند.
- افزایش نداشتن شمارنده لزوماً به معنی صفر بودن مصرف کل اینترنت دستگاه نیست؛ این شمارنده فقط مسیر Relay برنامه را پوشش می‌دهد.

## ۱۱. نصب برنامه روی دستگاه کاربر

برای نصب Hiddify، v2rayNG یا v2rayN و واردکردن لینک اشتراک روی Android، iPhone/iPad، Windows، macOS و Linux، [راهنمای نصب کلاینت‌ها](GUIDE_CLIENTS.md) را بخوانید.

## ۱۲. ادامهٔ راهنما

- [نصب برنامه‌های کلاینت](GUIDE_CLIENTS.md)
- [VPS لینوکس](GUIDE_VPS.md)
- [Render](GUIDE_RENDER.md)
- [Railway](GUIDE_RAILWAY.md)
- [Shiprr.app](GUIDE_SHIPRR.md)
- [Cloudflare](GUIDE_CLOUDFLARE.md)
- [هاست اشتراکی](GUIDE_SHARED_HOSTING.md)
- [متغیرهای محیطی و ذخیره‌سازی](GUIDE_ENVIRONMENT_STORAGE.md)
- [عیب‌یابی](GUIDE_TROUBLESHOOTING.md)
