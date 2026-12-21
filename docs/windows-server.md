<div dir="rtl">

# راهنمای نصب JinX v1.0 روی Windows Server

[← برگشت به README](../README.md) · [Railway](railway.md) · [Linux VPS](linux-vps.md) · [Cloudflare](cloudflare.md)

JinX یک سرویس Docker یکپارچه‌ست: پنل PasarGuard + هسته‌ی Xray + nginx، همه داخل **یک** کانتینر و روی پورت داخلی `8080`. ایمیج JinX یک ایمیج **لینوکسی** هست، پس روی Windows Server هم باید به‌صورت **Linux container** اجرا بشه — با Docker Desktop روی WSL2، یا Docker Engine داخل خود WSL2.

پنل بعد از نصب اینجاست:

```text
https://YOUR_DOMAIN/dashboard/
```

> مسیر پیشنهادی برای تولید همچنان [Linux VPS](linux-vps.md) + [Cloudflare](cloudflare.md) هست؛ این راهنما برای وقتیه که سرور ویندوزی داری و می‌خوای JinX رو همون‌جا بالا بیاری.

---

## پیش‌نیازها

- Windows Server با دسترسی Administrator
- قابلیت مجازی‌سازی (Virtualization) فعال روی سرور/VM — برای WSL2 لازمه
- یک دامنه (یا ساب‌دامنه) که DNSش رو بتونی تنظیم کنی، مثلاً `panel.example.com`
- یک راه برای رسوندن ترافیک عمومی `443` با TLS به سرویس: ریورس‌پروکسی روی خود سرور، یا **Cloudflare Tunnel** (روی ویندوز معمولاً راحت‌ترین راهه؛ ببین [cloudflare.md](cloudflare.md))
- اپ تست کانفیگ روی گوشی: **v2rayNG** (اندروید) یا **V2Box** (آیفون/اندروید)

> ⚠️ **کانتینر لینوکسی اجباریه.** اگه Docker روی حالت Windows containers باشه، JinX اجرا نمی‌شه. حتماً روی **Linux containers** باشه.

---

## قدم‌به‌قدم: از صفر تا پنل

همه‌ی دستورها توی **PowerShell** با دسترسی Administrator اجرا می‌شن، مگر جایی که گفته شده.

### ۱) WSL2 رو نصب کن

```powershell
wsl --install
```

بعد از نصب، سرور رو ری‌استارت کن و وضعیت رو چک کن:

```powershell
wsl --status
wsl --list --verbose
```

مطمئن شو توزیع پیش‌فرض روی نسخه‌ی **2** هست.

### ۲) Docker رو نصب کن — یکی از دو راه

#### راه الف) Docker Desktop با WSL2 (پیشنهادی برای شروع)

1. Docker Desktop رو از سایت Docker دانلود و نصب کن.
2. توی تنظیماتش مطمئن شو **Use the WSL 2 based engine** فعاله.
3. مطمئن شو حالت کانتینر روی **Linux containers** هست (اگه روی Windows containers بود، از منوی Docker Desktop گزینه‌ی **Switch to Linux containers** رو بزن).
4. Docker Desktop رو اجرا کن و صبر کن کامل بالا بیاد.
5. توی PowerShell چک کن:

```powershell
docker --version
docker compose version
docker info --format "{{.OSType}}"
```

خروجی دستور آخر باید `linux` باشه.

> نکته: روی Windows Server، Docker Desktop ممکنه محدودیت لایسنس/پشتیبانی داشته باشه و برای اجرای دائمی به‌عنوان سرویس همیشه روشن، باید لاگین کاربر و اجرای خودکارش رو در نظر بگیری. اگه این موضوع برات مسئله‌ست، راه ب رو برو.

#### راه ب) Docker Engine داخل WSL2

توی توزیع WSL2 (مثلاً Ubuntu) Docker Engine رو نصب کن و دستورهای Docker رو از داخل همون محیط لینوکسی بزن. در این حالت مسیر فایل‌ها لینوکسی‌ان و بقیه‌ی قدم‌ها شبیه [راهنمای Linux VPS](linux-vps.md) می‌شن. توجه کن که WSL2 باید همیشه در حال اجرا بمونه تا سرویس قطع نشه.

بقیه‌ی این راهنما بر اساس راه الف (PowerShell + Docker Desktop) نوشته شده.

### ۳) پروژه رو بگیر

```powershell
cd C:\
git clone https://github.com/Super-Jinx0/Jinx.git
cd C:\Jinx
```

(اگه ریپوی خودت رو Fork کردی، آدرس همون رو بذار. اگه Git نصب نیست، ZIP ریپو رو دانلود و توی `C:\Jinx` باز کن.)

توی ریشه‌ی پروژه فایل `docker-compose.yml` هست: یک سرویس به اسم `jinx` که از `.` بیلد می‌شه، پورت `"${JINX_PORT:-8080}:8080"` رو منتشر می‌کنه، Volume به اسم `jinx-data` رو روی `/var/lib/pasarguard` داخل کانتینر سوار می‌کنه، متغیرها رو از `.env` می‌خونه و `restart: unless-stopped` داره.

> مسیرهای ویندوزی رو با بک‌اسلش بنویس: `C:\Jinx`، `C:\Jinx\.env` و غیره. مسیر داخل کانتینر (`/var/lib/pasarguard`) لینوکسیه و همون‌طور می‌مونه.

### ۴) فایل `.env` رو بساز

```powershell
Copy-Item .env.example .env
notepad C:\Jinx\.env
```

مقادیر رو تنظیم کن (دامنه‌ی خودت رو بذار):

```text
PUBLIC_DOMAIN=panel.example.com
CONFIG_TITLE=Super JinX
DEMO_RESELLER=off
JINX_PORT=8080
```

جدول کامل متغیرها پایین‌تر اومده.

### ۵) JinX رو بالا بیار

```powershell
cd C:\Jinx
docker compose up -d --build
docker compose ps
docker compose logs -f jinx
```

سلامت سرویس رو روی خود سرور چک کن:

```powershell
Invoke-WebRequest http://127.0.0.1:8080/healthz
docker exec super-jinx curl -s 127.0.0.1:8101/jx-status   # وضعیت نگهبان‌ها (فقط داخل سرور)
```

اولی سلامت کلی سرویسه و دومی وضعیت نگهبان‌ها (Guard) رو نشون می‌ده.

> 🚨 داده‌ها داخل Volume به اسم `jinx-data` و روی مسیر `/var/lib/pasarguard` داخل کانتینر ذخیره می‌شن. **اگه این Volume حذف بشه، همه‌ی کاربرها و اشتراک‌ها پاک می‌شن.** هیچ‌وقت `docker compose down -v` نزن مگر اینکه واقعاً بخوای از صفر شروع کنی.

### ۶) ترافیک عمومی 443 با TLS رو به سرویس برسون

کانفیگ‌ها روی پورت `443` با TLS و از طریق دامنه‌ی عمومی تو کار می‌کنن. پس باید ترافیک `443` با TLS به `127.0.0.1:8080` برسه و **WebSocket Upgrade** و **SNI/Host** حفظ بشن. دو راه عملی روی ویندوز:

#### راه الف) Cloudflare Tunnel — راحت‌ترین روی ویندوز

`cloudflared` رو روی سرور نصب کن و یک Tunnel بساز که هاست‌نیم دامنه‌ت رو به `http://localhost:8080` وصل کنه. قدم‌های کامل توی [راهنمای Cloudflare](cloudflare.md) اومده. مزیتش اینه که لازم نیست پورت ورودی روی سرور باز کنی و گواهی TLS رو Cloudflare مدیریت می‌کنه. در این حالت `PUBLIC_DOMAIN` همون هاست‌نیم Cloudflare هست.

#### راه ب) ریورس‌پروکسی روی خود سرور (Caddy برای ویندوز)

Caddy نسخه‌ی ویندوزی داره و گواهی Let's Encrypt رو خودکار می‌گیره. یک فایل `C:\Caddy\Caddyfile` بساز:

```text
panel.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

و اجراش کن:

```powershell
cd C:\Caddy
.\caddy.exe run
```

برای اجرای دائمی، Caddy رو به‌عنوان Windows Service نصب کن تا با ری‌استارت سرور خودش بالا بیاد. در این راه، رکورد DNS دامنه باید مستقیم به آی‌پی سرور اشاره کنه و پورت‌های `80` و `443` روی فایروال باز باشن (قدم بعدی).

> اگه از nginx روی ویندوز استفاده می‌کنی، هدرهای WebSocket (`Upgrade`/`Connection`) و `Host` رو دقیقاً مثل مثال [راهنمای Linux VPS](linux-vps.md) تنظیم کن.

### ۷) قانون‌های Windows Firewall

فقط پورت‌هایی رو باز کن که واقعاً لازم داری:

```powershell
# فقط اگه ریورس‌پروکسی روی خود سروره و ترافیک مستقیم میاد:
New-NetFirewallRule -DisplayName "JinX HTTPS 443" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow
New-NetFirewallRule -DisplayName "JinX HTTP 80" -Direction Inbound -Protocol TCP -LocalPort 80 -Action Allow

# فقط برای تست مستقیم پنل روی 8080 (بعد از تست حذفش کن):
New-NetFirewallRule -DisplayName "JinX Panel 8080 (temp)" -Direction Inbound -Protocol TCP -LocalPort 8080 -Action Allow

# فقط اگه این سرور لوکیشن (نود) هست:
New-NetFirewallRule -DisplayName "JinX Node 62050" -Direction Inbound -Protocol TCP -LocalPort 62050 -Action Allow
```

حذف قانون تست `8080` بعد از تموم شدن کار:

```powershell
Remove-NetFirewallRule -DisplayName "JinX Panel 8080 (temp)"
```

> اگه از Cloudflare Tunnel استفاده می‌کنی، برای ترافیک اصلی نیازی به باز کردن `443`/`8080` به اینترنت نداری. پورت `62050` فقط برای لوکیشن‌هاست و از پروکسی Cloudflare رد نمی‌شه؛ باید مستقیم و باز بمونه ([cloudflare.md](cloudflare.md)).

### ۸) وارد پنل شو

```text
https://YOUR_DOMAIN/dashboard/
```

- دفعه‌ی اول ممکنه صفحه‌ی «در حال آماده شدن» JinX رو ببینی؛ صبر کن تا خودش وارد پنل بشه.
- ورود اول: نام کاربری `Admin` و رمز `Admin`.
- 🔐 **بلافاصله بعد از اولین ورود، رمز رو عوض کن.**
- مطمئن شو `DEMO_RESELLER=off` هست تا نماینده‌ی دمو فعال نمونه.

### ۹) اولین اشتراک رو بساز و تست کن

هر اشتراک JinX **۲۰ کانفیگ** داره: ۱۴ کانفیگ اصلی + ۶ کانفیگ Shield، همه روی پورت `443` با TLS و از طریق دامنه‌ی عمومی تو.

1. توی پنل، از منو برو به **«ساخت اشتراک»**.
2. **ساخت تکی:** اطلاعات یک اشتراک رو وارد کن و بساز.
3. **ساخت گروهی:** با دکمه‌ی ساخت گروهی، با یک کلیک **۱۰ اشتراک یکجا** ساخته می‌شن.
4. لینک اشتراک رو کپی کن و توی **v2rayNG** یا **V2Box** روی گوشی Import کن (از کلیپ‌بورد یا QR).
5. یکی از ۲۰ کانفیگ رو انتخاب کن، وصل شو و یک سایت رو باز کن.
6. بقیه‌ی کانفیگ‌ها (مخصوصاً Shieldها) رو هم تست کن.

---

## متغیرهای محیطی (`.env`)

| متغیر | مثال | توضیح |
|---|---|---|
| `PUBLIC_DOMAIN` | `panel.example.com` | دامنه‌ی عمومی، **بدون** `https://`. کانفیگ‌ها با همین دامنه روی `443` با TLS ساخته می‌شن. اگه Cloudflare جلوست، هاست‌نیم Cloudflare رو بذار |
| `CONFIG_TITLE` | `Super JinX` | اسم گروه ساب و عنوان روی کانفیگ‌ها (اختیاری؛ از پنل هم قابل تغییره: منوی «اسم گروه ساب»، و مقدار پنل اولویت داره) |
| `DEMO_RESELLER` | `off` | نماینده‌ی دمو رو خاموش می‌کنه؛ برای استفاده‌ی واقعی `off` باشه |
| `JINX_PORT` | `8080` | پورت روی خود سرور که به پورت داخلی `8080` کانتینر وصل می‌شه (`"${JINX_PORT:-8080}:8080"`) |
| `JINX_MODE` | `node` | فقط برای لوکیشن اضافه؛ برای سرویس اصلی نذار |
| `JINX_CODE` | کد از پنل | فقط برای لوکیشن اضافه، از صفحه‌ی Locations پنل اصلی |
| `JINX_LOCATION` | `Germany` | اسم لوکیشن (اختیاری، فقط برای نود) |

بعد از تغییر `.env`:

```powershell
cd C:\Jinx
docker compose up -d
```

---

## لوکیشن اضافه (اختیاری)

برای لوکیشن دوم، روی سرور دیگه (یا سرویس جدا) همون پروژه رو با این متغیرها بالا بیار:

```text
JINX_MODE=node
JINX_CODE=<کدی که از صفحه‌ی Locations پنل اصلی گرفتی>
JINX_LOCATION=<اسم لوکیشن>
PUBLIC_DOMAIN=<دامنه‌ی خود لوکیشن>
```

شرایط لوکیشن:

- به **دامنه‌ی خودش** نیاز داره که به پورت `8080` سرویس نود برسه (با ریورس‌پروکسی TLS روی `443` یا Tunnel).
- هسته‌ی نود باید با یک **پورت TCP عمومی `62050`** از بیرون قابل دسترس باشه؛ قانون فایروالش توی قدم ۷ اومده و باید به سرویس نود برسه.
- Volume لوکیشن هم روی `/var/lib/pasarguard` پایدار بمونه.

---

## ری‌استارت و آپدیت

ری‌استارت سرویس:

```powershell
cd C:\Jinx
docker compose restart
docker compose ps
```

آپدیت به نسخه‌ی جدید:

```powershell
cd C:\Jinx
git pull
docker compose up -d --build
docker compose logs -f jinx
```

بعد از آپدیت، پنل و یک کانفیگ رو تست کن. تا وقتی Volume `jinx-data` سر جاشه، داده‌ها پاک نمی‌شن.

> ⚠️ بعد از ری‌استارت خود Windows Server، مطمئن شو Docker Desktop (یا WSL2 + Docker Engine) خودش بالا میاد و کانتینر JinX با `restart: unless-stopped` دوباره اجرا می‌شه. این رو حتماً یک بار با ری‌استارت واقعی سرور تست کن.

---

## بکاپ و برگردوندن بکاپ

داده‌ها توی Volume به اسم `jinx-data` هستن. بکاپ گرفتن توی PowerShell:

```powershell
cd C:\Jinx
docker run --rm -v jinx-data:/data -v "${PWD}:/backup" alpine tar czf /backup/pasarguard-backup.tar.gz -C /data .
Get-ChildItem C:\Jinx\pasarguard-backup.tar.gz
```

فایل بکاپ رو یک جای امن بیرون از سرور نگه دار.

برگردوندن بکاپ (مثلاً روی سرور جدید، یا مهاجرت از Railway):

```powershell
cd C:\Jinx
docker compose down
docker run --rm -v jinx-data:/data -v "${PWD}:/backup" alpine sh -c "cd /data && tar xzf /backup/pasarguard-backup.tar.gz"
docker compose up -d
```

> ✅ اگه داده‌های `/var/lib/pasarguard` درست برگردونده بشن، کاربرها، اشتراک‌ها و مسیرهای کانفیگ سر جاشون می‌مونن. اگه دامنه عوض بشه لینک اشتراک‌ها عوض می‌شن؛ با نگه داشتن همون دامنه روی Cloudflare، کاربرها تغییری حس نمی‌کنن. مسیر مهاجرت از Railway توی [railway.md](railway.md) اومده.

اسم واقعی Volume رو با این دستور ببین (ممکنه پیشوند اسم پروژه داشته باشه، مثلاً `jinx_jinx-data`):

```powershell
docker volume ls
```

---

## عیب‌یابی

| مشکل | علت احتمالی | راه حل |
|---|---|---|
| کانتینر بالا نمیاد / خطای ایمیج لینوکسی | Docker روی Windows containers هست | از منوی Docker Desktop گزینه‌ی **Switch to Linux containers** رو بزن؛ `docker info --format "{{.OSType}}"` باید `linux` بده |
| WSL2 نصب/اجرا نمی‌شه | مجازی‌سازی روی سرور/VM خاموشه | Virtualization رو توی BIOS/تنظیمات VM فعال کن؛ `wsl --status` رو چک کن |
| پنل روی `127.0.0.1:8080` جواب می‌ده ولی روی دامنه نه | ریورس‌پروکسی/Tunnel/DNS/فایروال | وضعیت Caddy یا Tunnel، رکورد DNS و قانون‌های فایروال `443`/`80` رو چک کن |
| خطای 502 | کانتینر هنوز بالا نیومده یا کرش کرده | `docker compose ps` و `docker compose logs -f jinx`؛ صبر کن آماده‌سازی تموم بشه؛ آمار زنده‌ی پنل رو چک کن |
| صفحه‌ی «آماده شدن» مونده | بوت اول طول می‌کشه یا خطا داره | چند دقیقه صبر کن؛ لاگ‌ها و `http://127.0.0.1:8080/healthz` رو روی سرور ببین |
| بعد از ری‌استارت سرور سرویس بالا نیومد | Docker Desktop/WSL2 خودکار اجرا نشده | اجرای خودکار Docker Desktop رو فعال کن یا Docker Engine داخل WSL2 رو به‌صورت سرویس دربیار؛ با ری‌استارت واقعی تست کن |
| بعد از آپدیت کاربرها پاک شدن | Volume حذف شده (`down -v`) | Volume `jinx-data` روی `/var/lib/pasarguard` باید بمونه؛ از بکاپ برگردون |
| کانفیگ‌ها خالی‌ان | `PUBLIC_DOMAIN` تنظیم نشده/اشتباهه | توی `C:\Jinx\.env` بدون `https://` دامنه‌ی عمومی رو بذار، بعد `docker compose up -d` |
| کانفیگ وصل نمی‌شه ولی پنل باز می‌شه | WebSocket Upgrade یا Host/SNI رد نمی‌شه | تنظیم ریورس‌پروکسی/Tunnel رو چک کن؛ توی Cloudflare گزینه‌ی **WebSockets** روشن باشه ([cloudflare.md](cloudflare.md)) |
| لوکیشن join نمی‌شه | `JINX_CODE` اشتباه، دامنه‌ی لوکیشن یا پورت `62050` بسته | کد رو از صفحه‌ی Locations دوباره بگیر؛ دامنه‌ی نود و قانون فایروال `62050` رو چک کن |
| Cloudflare خطای 522/525/526 می‌ده | DNS/SSL بین Cloudflare و سرور | [cloudflare.md](cloudflare.md): حالت **Full (Strict)** و گواهی معتبر روی origin |
| دامنه‌ی Railway ساخته نمی‌شه | — | این مشکل مخصوص Railway هست؛ [railway.md](railway.md) رو ببین |

---

## نیاز به تست زنده روی Windows Server

این موارد باید روی یک Windows Server واقعی تست و تأیید بشن:

- نصب WSL2 و Docker Desktop روی نسخه‌ی دقیق Windows Server تو، و محدودیت‌های لایسنس/پشتیبانی Docker Desktop روی سرور.
- رفتار اجرای خودکار بعد از ری‌استارت سرور: بالا اومدن Docker Desktop/WSL2 بدون لاگین دستی و برگشتن کانتینر JinX.
- اسم واقعی Volume ساخته‌شده توسط Compose (با یا بدون پیشوند) و درستی دستورهای بکاپ/برگردوندن توی PowerShell، مخصوصاً مسیر `"${PWD}:/backup"`.
- اجرای Caddy ویندوزی به‌عنوان Windows Service و گرفتن/تمدید گواهی، یا پایداری Cloudflare Tunnel به‌عنوان سرویس.
- رسیدن ترافیک WebSocket کانفیگ‌ها از ریورس‌پروکسی/Tunnel انتخابی با تست واقعی روی v2rayNG/V2Box.
- قانون‌های Windows Firewall و فایروال احتمالی ارائه‌دهنده‌ی سرور برای پورت‌های `443` و `62050`.

</div>

---

<div align="center">

**همکاری سوپر جینکس با محمدصادق افغان**

پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)

</div>
