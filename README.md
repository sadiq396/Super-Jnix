<div align="center">
  <img src="jinx-logo.jpg" alt="لوگوی اصلی سـوپـر جـینکـس" width="190" />
  <h1>سـوپـر جـینکـس</h1>
  <h2>ᵛ¹‧⁰</h2>
  <p><strong>پنل فارسی مدیریت کانفیگ، اشتراک و اتصال‌های VLESS</strong></p>
  <p>رابط راست‌چین • طراحی مشکی، قرمز و سفید • مدیریت متمرکز • آمار زنده</p>
  <p>
    <img src="https://img.shields.io/badge/Version-1.0-e50924?style=for-the-badge&labelColor=111111" alt="نسخه ۱٫۰" />
    <img src="https://img.shields.io/badge/Python-3.11%2B-111111?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11 یا جدیدتر" />
    <img src="https://img.shields.io/badge/FastAPI-پنل_وب-111111?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Docker-آماده-111111?style=for-the-badge&logo=docker&logoColor=white" alt="Docker" />
  </p>
  <p>
    <a href="GUIDE_VPS.md"><img src="https://img.shields.io/badge/VPS-Linux_Server-111111?style=for-the-badge&logo=linux&logoColor=white&labelColor=e50924" alt="راهنمای VPS" /></a>
    <a href="GUIDE_AWS_EC2.md"><img src="https://img.shields.io/badge/Amazon-AWS_EC2-111111?style=for-the-badge&logo=amazonaws&logoColor=white&labelColor=e50924" alt="راهنمای Amazon AWS EC2" /></a>
    <a href="GUIDE_SHARED_HOSTING.md"><img src="https://img.shields.io/badge/Shared_Hosting-میزبانی_اشتراکی-111111?style=for-the-badge&logo=cpanel&logoColor=white&labelColor=e50924" alt="راهنمای هاست اشتراکی" /></a>
    <a href="GUIDE_RAILWAY.md"><img src="https://img.shields.io/badge/Railway-استقرار_ابری-111111?style=for-the-badge&logo=railway&logoColor=white&labelColor=e50924" alt="راهنمای Railway" /></a>
  </p>
</div>

---

## معرفی پروژه

**سـوپـر جـینکـس ᵛ¹‧⁰** یک پنل فارسی و راست‌چین برای مدیریت کانفیگ‌های VLESS، اشتراک‌های تکی و گروهی، مصرف کاربران، اتصال‌ها و سرویس‌های انتقال WebSocket و XHTTP است.

این مخزن برای نمایش و توسعهٔ پروژه در GitHub آماده شده است. لوگوی اصلی در بالای همین صفحه قرار دارد و نشان‌های تصویری محیط‌های استقرار، به راهنمای فارسی هر بخش پیوند داده شده‌اند.

> **هشدار امنیتی ورود اولیه:** در نصب تازه، نام کاربری و رمز پیش‌فرض `Admin` / `Admin` است. این اطلاعات فقط برای ورود اولیه هستند. پیش از قرار دادن سرویس در دسترس اینترنت عمومی، رمز را تغییر دهید و یک `SECRET_KEY` تصادفی و اختصاصی تعریف کنید.

## محیط‌های قابل بررسی برای استقرار

<div align="center">
  <table>
    <tr>
      <td align="center" width="50%">
        <a href="GUIDE_VPS.md"><img src="https://img.shields.io/badge/VPS-Linux-111111?style=for-the-badge&logo=linux&logoColor=white&labelColor=e50924" alt="VPS Linux" /></a>
        <h3>سرور مجازی (VPS)</h3>
        <p>گزینهٔ پیشنهادی برای اجرای دائمی پنل و رله، با کنترل بیشتر روی شبکه، فایروال و سرویس‌ها.</p>
        <a href="GUIDE_VPS.md">مشاهدهٔ راهنمای نصب VPS ←</a>
      </td>
      <td align="center" width="50%">
        <a href="GUIDE_AWS_EC2.md"><img src="https://img.shields.io/badge/Amazon_AWS-EC2-111111?style=for-the-badge&logo=amazonaws&logoColor=white&labelColor=e50924" alt="Amazon AWS EC2" /></a>
        <h3>سرور آمازون (AWS EC2)</h3>
        <p>راهنمای ساخت نمونهٔ EC2، تنظیم دسترسی شبکه، IP، سرویس خودکار و HTTPS.</p>
        <a href="GUIDE_AWS_EC2.md">مشاهدهٔ راهنمای AWS ←</a>
      </td>
    </tr>
    <tr>
      <td align="center" width="50%">
        <a href="GUIDE_SHARED_HOSTING.md"><img src="https://img.shields.io/badge/Shared_Hosting-ASGI_Required-111111?style=for-the-badge&logo=cpanel&logoColor=white&labelColor=e50924" alt="هاست اشتراکی سازگار" /></a>
        <h3>هاست اشتراکی</h3>
        <p>فقط برای میزبان‌هایی که اجرای دائمی ASGI، پشتیبانی WebSocket، TCP خروجی و ذخیره‌سازی پایدار را واقعاً ارائه می‌کنند.</p>
        <a href="GUIDE_SHARED_HOSTING.md">مشاهدهٔ چک‌لیست سازگاری هاست ←</a>
      </td>
      <td align="center" width="50%">
        <a href="GUIDE_RAILWAY.md"><img src="https://img.shields.io/badge/Railway-Cloud_Deploy-111111?style=for-the-badge&logo=railway&logoColor=white&labelColor=e50924" alt="Railway" /></a>
        <h3>Railway</h3>
        <p>راهنمای استقرار از GitHub، تنظیم متغیرها، Volume پایدار، دامنه و پشتیبان‌گیری.</p>
        <a href="GUIDE_RAILWAY.md">مشاهدهٔ راهنمای Railway ←</a>
      </td>
    </tr>
  </table>
</div>

> **نکتهٔ مهم دربارهٔ سازگاری:** نمایش نشان یک پلتفرم به معنی تضمین اجرای همهٔ قابلیت‌ها روی آن نیست. برای رلهٔ واقعی، میزبان باید اتصال TCP خروجی، WebSocket و اجرای دائمی فرایند را مجاز کند. هاست اشتراکی معمولی که فقط PHP یا فایل ایستا ارائه می‌دهد، برای موتور رله مناسب نیست. قبل از استفادهٔ عملیاتی، راهنمای محیط مقصد و آزمون اتصال واقعی را انجام دهید.

## امکانات اصلی

- داشبورد واکنش‌گرا با آمار زنده از طریق Server-Sent Events و polling پشتیبان، بدون بارگذاری مجدد صفحه.
- رابط فارسی و راست‌چین با پالت ثابت مشکی، قرمز و سفید.
- فرم ورود با امکان نمایش و مخفی‌کردن رمز عبور.
- مدیریت کانفیگ VLESS، محدودیت حجم، محدودیت سرعت، تاریخ انقضا و سقف IP.
- مدیریت اشتراک تکی و گروهی، لینک عمومی اشتراک، QR و نمایش اطلاعات مصرف.
- رلهٔ VLESS/WebSocket و دو مسیر XHTTP یعنی `packet-up` و `stream-up`.
- ذخیره‌سازی وضعیت، پشتیبان‌گیری و بازیابی، گزارش فعالیت و پایش سلامت.
- راهنماهای فارسی برای VPS، Amazon AWS EC2، Railway و هاست اشتراکیِ سازگار.

## شروع سریع

**پیش‌نیاز:** Python 3.11 یا جدیدتر.

```bash
git clone https://github.com/OWNER/REPOSITORY.git
cd REPOSITORY
python -m venv .venv
source .venv/bin/activate                 # ویندوز: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
# مقدار تولیدشده را به عنوان SECRET_KEY در فایل .env قرار دهید.
set -a; . ./.env; set +a
uvicorn main:app --host 0.0.0.0 --port 8000
```

سپس نشانی `http://127.0.0.1:8000/login` را باز کنید. قبل از نخستین اجرا، فایل `.env` را تکمیل کنید و رمز اولیه را تغییر دهید. اگر فایل وضعیت قدیمی وجود دارد، اعتبارنامهٔ ذخیره‌شده ممکن است بر مقدار محیطی اولویت داشته باشد؛ پیش از مهاجرت از `DATA_DIR` نسخهٔ پشتیبان بگیرید.

## تنظیمات مهم

| متغیر | کاربرد |
|---|---|
| `ADMIN_USERNAME` | نام کاربری اولیه؛ مقدار پیش‌فرض `Admin` |
| `ADMIN_PASSWORD` | رمز اولیه؛ مقدار پیش‌فرض `Admin` فقط برای راه‌اندازی اولیه |
| `SECRET_KEY` | کلید محرمانه و ثابت برای نشست‌ها و هش‌های سازگار |
| `DATA_DIR` | مسیر ذخیره‌سازی پایدار فایل وضعیت و کلید داخلی |
| `PORT` | پورت برنامه؛ در میزبان‌های ابری معمولاً خودکار تنظیم می‌شود |
| `TRUST_PROXY_HEADERS` | اعتماد به هدرهای پراکسی؛ فقط پشت پراکسی قابل اعتماد فعال شود |
| `TRUSTED_PROXIES` | فهرست IP پراکسی‌های مجاز برای ارسال هدرهای Forwarded |
| `VPN_COUNTRY_CODE` | برچسب کشور در اطلاعات کلاینت؛ مسیر خروجی را تغییر نمی‌دهد |
| `ENABLE_XHTTP_QUICK_CREATE` | کنترل ساخت سریع برخی پروفایل‌های XHTTP |

## راهنماهای فارسی

| بخش | راهنما |
|---|---|
| راهنمای کلی استقرار | [انتخاب محیط و مراحل مشترک](DEPLOYMENT.md) |
| VPS | [نصب روی سرور مجازی لینوکس](GUIDE_VPS.md) |
| Amazon AWS | [ساخت و راه‌اندازی AWS EC2](GUIDE_AWS_EC2.md) |
| Railway | [استقرار، Volume و متغیرها](GUIDE_RAILWAY.md) |
| هاست اشتراکی | [بررسی سازگاری پیش از نصب](GUIDE_SHARED_HOSTING.md) |
| نصب عمومی | [راهنمای نصب و راه‌اندازی](INSTALL.md) |
| اشتراک‌ها | [راهنمای پنل اشتراک](GUIDE_PANEL_SUBSCRIPTIONS.md) |
| پشتیبان‌گیری | [بکاپ و بازیابی اطلاعات](GUIDE_BACKUP_RESTORE.md) |
| امنیت | [تنظیمات امنیتی و سخت‌سازی](SECURITY.md) |
| عیب‌یابی | [خطاهای رایج و راه‌حل‌ها](GUIDE_TROUBLESHOOTING.md) |
| انتشار در GitHub | [راهنمای بارگذاری مخزن](UPLOAD_GITHUB.md) |

## آزمون و بررسی

```bash
python -m py_compile main.py pages.py relay_vless.py speed_limit.py xhttp_siz10.py
python -m unittest discover -s tests -v
```

گزارش آزمون در [TEST_REPORT.md](TEST_REPORT.md) و شرح فایل‌های بازنویسی‌شده و حفظ‌شده در [CHANGE_REPORT.md](CHANGE_REPORT.md) قرار دارد. موفقیت تست محلی به معنی تأیید روی همهٔ VPSها، ارائه‌دهندگان یا کلاینت‌های واقعی نیست؛ اتصال WebSocket و XHTTP را روی میزبان مقصد نیز آزمایش کنید.

## ساختار پروژه

```text
main.py          هستهٔ FastAPI، ورود، API، ذخیره‌سازی و آمار
pages.py         رابط ورود، داشبورد و درگاه عمومی اشتراک
relay_vless.py   پردازش و رلهٔ VLESS/WebSocket
xhttp_siz10.py   نشست‌ها و مسیرهای XHTTP
speed_limit.py   محدودکنندهٔ سرعت Token Bucket
assets/          فایل‌های استاتیک محلی
tests/           آزمون‌های رگرسیون و پروتکل
.github/         گردش خودکار بررسی کد در GitHub
GUIDE_*.md       راهنماهای نصب، استقرار و نگهداری
```

## نکات نگهداری

- از پوشهٔ `DATA_DIR` به‌صورت منظم نسخهٔ پشتیبان تهیه کنید؛ فایل وضعیت و کلیدهای داخلی محرمانه‌اند و نباید در مخزن عمومی GitHub قرار گیرند.
- وضعیت اصلی این نسخه فایل‌محور است. چند نمونهٔ هم‌زمان را با یک فایل JSON مشترک اجرا نکنید؛ چنین معماری‌ای به پایگاه دادهٔ مشترک و قفل توزیع‌شده نیاز دارد.
- برای سازگاری رله، میزبان باید اتصال TCP خروجی و WebSocket را مجاز کند.
- حساب `Admin` با رمز اولیه را در اینترنت عمومی باقی نگذارید.

---

<div align="center">
  <img src="jinx-logo.jpg" alt="لوگوی سـوپـر جـینکـس" width="72" />
  <p><strong>سـوپـر جـینکـس ᵛ¹‧⁰</strong></p>
  <p>هـمـکاری سـوپـر جـینکـس با مـحـمـدصـادق افغان</p>
  <p>متعلق به سـوپـر جـینکـس</p>
</div>
