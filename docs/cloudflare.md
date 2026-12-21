<div dir="rtl">

# راهنمای Cloudflare برای JinX v1.0

[← برگشت به README](../README.md) · [Railway](railway.md) · [Linux VPS](linux-vps.md) · [Windows Server](windows-server.md)

> **اول حقیقت رو شفاف بگیم:** هسته و پنل JinX روی **Cloudflare Workers یا Pages اجرا نمی‌شن**. Workers/Pages برای کدهای کوتاه‌مدت و بدون سرور (serverless) هستن؛ JinX به یک سرور همیشه‌روشن، باینری Xray، کانتینر Docker و اتصال‌های طولانی WebSocket نیاز داره که اونجا جایی ندارن.
>
> نقش Cloudflare اینه که **جلوی** JinX بشینه: DNS + پروکسی + SSL روی دامنه‌ی تو، یا **Cloudflare Tunnel** برای VPS/Windows تا بدون باز کردن پورت ورودی به سرویس برسی. خود JinX همیشه روی یکی از این‌ها اجرا می‌شه: [Railway](railway.md)، [Linux VPS](linux-vps.md) یا [Windows Server](windows-server.md).

معماری درست این‌طوریه:

```text
کاربر (v2rayNG / V2Box / مرورگر)
        │  HTTPS روی پورت 443 با TLS
        ▼
Cloudflare  ←  دامنه‌ی تو: DNS + پروکسی + SSL
        │
        ▼
Origin تو: Railway / Linux VPS / Windows Server
        │  پورت داخلی 8080
        ▼
JinX (PasarGuard + Xray + nginx در یک کانتینر)
```

پنل روی هاست‌نیم Cloudflare تو اینجاست:

```text
https://YOUR_DOMAIN/dashboard/
```

و `PUBLIC_DOMAIN` توی تنظیمات JinX باید دقیقاً همین هاست‌نیم Cloudflare باشه (بدون `https://`).

---

## پیش‌نیازها

- یک دامنه که DNSش روی Cloudflare باشه (نیم‌سرورهای دامنه به Cloudflare اشاره کنن)
- JinX از قبل روی یکی از مسیرها بالا اومده باشه و روی origin جواب بده:
  - [Railway](railway.md): دامنه‌ی Railway با پورت `8080` ساخته شده باشه
  - [Linux VPS](linux-vps.md): ریورس‌پروکسی TLS (Caddy یا nginx+certbot) جلوی `127.0.0.1:8080`
  - [Windows Server](windows-server.md): ریورس‌پروکسی یا Tunnel جلوی `127.0.0.1:8080`
- اپ تست کانفیگ روی گوشی: **v2rayNG** (اندروید) یا **V2Box** (آیفون/اندروید)

---

## قدم‌به‌قدم: از صفر تا پنل روی دامنه‌ی Cloudflare

### ۱) رکورد DNS رو بساز

توی داشبورد Cloudflare، بخش **DNS → Records**، بسته به origin یکی از این‌ها رو بساز. اسم رکورد می‌تونه ساب‌دامنه باشه (مثلاً `panel`) یا دامنه‌ی اصلی (`@`).

| Origin | نوع رکورد | مقدار |
|---|---|---|
| Linux VPS / Windows Server با آی‌پی عمومی | `A` (و در صورت داشتن IPv6، `AAAA`) | آی‌پی عمومی سرور |
| Railway | `CNAME` | دامنه‌ای که Railway داده (مثلاً `something.up.railway.app`)؛ اگه دامنه‌ی اختصاصی رو توی Railway اضافه کردی، مقدار هدفی که Railway می‌ده رو بذار |
| Cloudflare Tunnel | خود Tunnel رکورد رو می‌سازه | بخش Tunnel پایین‌تر رو ببین |

### ۲) پروکسی (نارنجی) یا فقط DNS (خاکستری)؟

- **Proxied (ابر نارنجی):** ترافیک از Cloudflare رد می‌شه؛ آی‌پی origin پنهان می‌مونه و SSL و WebSocket از مسیر Cloudflare مدیریت می‌شن. برای JinX حالت معمول و پیشنهادی همینه.
- **DNS only (ابر خاکستری):** Cloudflare فقط DNS رو جواب می‌ده و کاربر مستقیم به origin وصل می‌شه؛ آی‌پی سرور معلومه و هیچ‌کدام از مزیت‌های پروکسی رو نداری. فقط برای عیب‌یابی موقت یا وقتی مستقیم لازمش داری استفاده کن.

> ⚠️ رکورد لوکیشن‌ها و پورت TCP اون‌ها رو با پروکسی قاطی نکن؛ بخش «لوکیشن‌ها و پورت 62050» پایین‌تر رو حتماً بخون.

### ۳) حالت SSL/TLS رو روی Full (Strict) بذار

توی داشبورد Cloudflare: **SSL/TLS → Overview → Full (Strict)**.

یعنی Cloudflare تا origin هم با TLS وصل می‌شه و گواهی origin رو اعتبارسنجی می‌کنه. برای همین origin باید **گواهی معتبر** داشته باشه:

- روی **Railway**: دامنه‌ی Railway خودش گواهی معتبر داره.
- روی **Linux VPS**: گواهی Caddy یا nginx+certbot (Let's Encrypt) معتبره.
- روی **Windows Server**: گواهی Caddy ویندوزی، یا گواهی Origin خود Cloudflare روی ریورس‌پروکسی.
- گزینه‌ی دیگه: **Cloudflare Origin Certificate** از بخش **SSL/TLS → Origin Server** بسازی و روی ریورس‌پروکسی origin نصبش کنی؛ این گواهی فقط برای اتصال Cloudflare به origin معتبره و دقیقاً برای همین کار ساخته شده.

> حالت‌های **Flexible** یا **Full** (بدون Strict) رو برای JinX استفاده نکن؛ یا اتصال تا origin رمز نمی‌شه یا گواهی بررسی نمی‌شه و هم امنیت کم می‌شه هم ممکنه ریدایرکت و خطاهای عجیب ببینی.

### ۴) WebSockets رو روشن کن

توی داشبورد Cloudflare: **Network → WebSockets → On**.

کانفیگ‌های JinX به WebSocket Upgrade نیاز دارن؛ اگه خاموش باشه، پنل ممکنه باز بشه ولی کانفیگ‌ها وصل نمی‌شن.

### ۵) پورت‌های HTTPS پروکسی‌شده رو بشناس

پروکسی Cloudflare فقط روی پورت‌های مشخصی HTTPS رو رد می‌کنه:

```text
443, 8443, 2053, 2083, 2087, 2096
```

کانفیگ‌های JinX روی پورت **`443`** با TLS ساخته می‌شن، پس در حالت عادی نیازی به تغییر پورت نداری. این لیست رو برای وقتی بدون که خواستی پورت جایگزین امتحان کنی؛ پورت‌های خارج از این لیست از پروکسی Cloudflare رد نمی‌شن.

### ۶) کش رو برای مسیرهای JinX دور بزن (Cache Bypass)

پنل، API و لینک‌های اشتراک نباید کش بشن. توی داشبورد Cloudflare از **Caching → Cache Rules** (یا Page Rules در پلن‌های قدیمی‌تر) یک قانون بساز که برای این مسیرها **Bypass cache** باشه:

```text
YOUR_DOMAIN/dashboard/*
YOUR_DOMAIN/api/*
YOUR_DOMAIN/sub/*
YOUR_DOMAIN/jinx/*
```

و به‌طور کلی هر مسیر کانفیگ/اشتراکی که JinX می‌سازه هم باید از کش دور بمونه. ساده‌ترین و امن‌ترین کار اینه که برای کل هاست‌نیم JinX قانون Bypass بذاری، مگر اینکه دلیل خاصی برای کش کردن بخشی از اون داشته باشی.

> اگه این قانون نباشه، ممکنه کاربر نسخه‌ی قدیمی صفحه‌ی اشتراک یا پاسخ API رو از کش بگیره و کانفیگ‌ها به‌روز نشن.

### ۷) `PUBLIC_DOMAIN` رو روی هاست‌نیم Cloudflare بذار

توی تنظیمات JinX (متغیرهای Railway یا فایل `.env` روی VPS/Windows):

```text
PUBLIC_DOMAIN=panel.example.com
CONFIG_TITLE=Super JinX
DEMO_RESELLER=off
```

- `PUBLIC_DOMAIN` = هاست‌نیم Cloudflare تو، **بدون** `https://` و بدون پورت.
- بعد از تغییر، سرویس رو Redeploy/ری‌استارت کن تا کانفیگ‌ها با دامنه‌ی درست ساخته بشن.

### ۸) وارد پنل شو و اولین اشتراک رو تست کن

```text
https://YOUR_DOMAIN/dashboard/
```

- ورود اول: نام کاربری `Admin` و رمز `Admin`؛ 🔐 **بلافاصله بعد از اولین ورود رمز رو عوض کن**.
- سلامت سرویس رو چک کن: `https://YOUR_DOMAIN/healthz` و وضعیت نگهبان‌ها: `(وضعیت نگهبان‌ها توی پنل: آمار زنده)`
- توی پنل از منو برو به **«ساخت اشتراک»**: ساخت **تکی** برای یک اشتراک، یا ساخت **گروهی** برای ساختن **۱۰ اشتراک با یک کلیک**.
- هر اشتراک **۲۰ کانفیگ** داره (۱۴ اصلی + ۶ Shield) روی پورت `443` با TLS از طریق دامنه‌ی Cloudflare تو.
- لینک اشتراک رو توی **v2rayNG** یا **V2Box** Import کن، کانفیگ‌ها رو دونه‌دونه تست کن و وصل شو.

---

## گزینه‌ی Tunnel برای VPS و Windows

اگه نمی‌خوای پورت ورودی روی سرور باز کنی (یا آی‌پی عمومی نداری)، از **Cloudflare Tunnel** استفاده کن:

1. توی داشبورد Cloudflare برو به **Zero Trust → Networks → Tunnels** و یک Tunnel جدید بساز.
2. `cloudflared` رو طبق دستور خود داشبورد روی VPS یا Windows Server نصب و به Tunnel وصل کن.
3. یک **Public Hostname** اضافه کن: هاست‌نیم دامنه‌ت (مثلاً `panel.example.com`) به سرویس محلی زیر وصل بشه:

```text
http://localhost:8080
```

4. رکورد DNS این هاست‌نیم رو خود Tunnel می‌سازه؛ لازم نیست دستی A/CNAME بسازی.
5. `PUBLIC_DOMAIN` رو همون هاست‌نیم بذار و WebSockets و Cache Bypass رو مثل قدم‌های بالا تنظیم کن.

در این حالت ترافیک از Tunnel به `127.0.0.1:8080` می‌رسه و نیازی به باز کردن `443`/`8080` روی فایروال سرور نیست. جزئیات سمت سرور توی [linux-vps.md](linux-vps.md) و [windows-server.md](windows-server.md) اومده.

---

## لوکیشن‌ها و پورت 62050 — مهم ⚠️

لوکیشن اضافه یعنی یک سرویس جدا با `JINX_MODE=node` و `JINX_CODE` از صفحه‌ی Locations پنل، با دامنه‌ی خودش روی `8080` و یک **پورت TCP عمومی `62050`** به هسته‌ی نود.

- بخش HTTPS لوکیشن (دامنه‌ش) می‌تونه مثل سرویس اصلی پشت Cloudflare باشه.
- اما **پورت TCP `62050` از پروکسی معمولی Cloudflare رد نمی‌شه.** پروکسی Cloudflare برای HTTP/HTTPS روی پورت‌های مشخصه، نه TCP خام دلخواه.
- رد کردن TCP خام از Cloudflare نیاز به محصول جدا و پولی **Cloudflare Spectrum** داره.
- پس در حالت عادی: **TCP `62050` نود رو مستقیم نگه دار** — روی VPS/Windows پورت رو روی فایروال باز کن، و روی Railway از TCP Proxy خود Railway استفاده کن ([railway.md](railway.md)). رکوردی که برای رسیدن به این پورت استفاده می‌شه نباید پشت پروکسی نارنجی باشه.

---

## نکته‌ی ایران و فیلترینگ آی‌پی‌های Cloudflare

صادقانه: توی ایران، آی‌پی‌های Cloudflare روی بعضی اپراتورها ممکنه فیلتر یا مختل بشن و این موضوع اپراتور به اپراتور و زمان به زمان فرق می‌کنه. Cloudflare تضمین دور زدن فیلترینگ نیست.

- کانفیگ‌های **Shield** و قابلیت‌های **آی‌پی تمیز (clean-IP)** JinX برای همین شرایط طراحی شدن و شانس اتصال رو بیشتر می‌کنن.
- حتماً روی **هر اپراتوری** که کاربرهات دارن (همراه اول، ایرانسل، رایتل، اینترنت ثابت و…) جدا تست کن؛ چیزی که روی یک اپراتور کار می‌کنه ممکنه روی دیگری کار نکنه.
- اگه روی یک اپراتور مسیر Cloudflare جواب نداد، کانفیگ‌های Shield و آی‌پی‌های تمیز رو امتحان کن و در صورت نیاز مسیر مستقیم (بدون پروکسی) رو هم به‌عنوان پشتیبان در نظر بگیر.

---

## متغیرهای محیطی مرتبط

| متغیر | مثال | توضیح |
|---|---|---|
| `PUBLIC_DOMAIN` | `panel.example.com` | هاست‌نیم Cloudflare تو، **بدون** `https://`. کانفیگ‌ها با همین دامنه روی `443` با TLS ساخته می‌شن |
| `CONFIG_TITLE` | `Super JinX` | اسم گروه ساب و عنوان روی کانفیگ‌ها (اختیاری؛ از پنل هم قابل تغییره: منوی «اسم گروه ساب»، و مقدار پنل اولویت داره) |
| `DEMO_RESELLER` | `off` | نماینده‌ی دمو رو خاموش می‌کنه؛ برای استفاده‌ی واقعی `off` باشه |
| `JINX_MODE` | `node` | فقط برای لوکیشن اضافه؛ برای سرویس اصلی نذار |
| `JINX_CODE` | کد از پنل | فقط برای لوکیشن اضافه، از صفحه‌ی Locations پنل اصلی |
| `JINX_LOCATION` | `Germany` | اسم لوکیشن (اختیاری، فقط برای نود) |
| `JINX_PORT` | `8080` | فقط روی VPS/Windows: پورت روی سرور که به `8080` کانتینر وصل می‌شه |

---

## آپدیت و بکاپ (سمت Cloudflare)

- خود Cloudflare چیزی برای آپدیت JinX نداره؛ آپدیت روی origin انجام می‌شه: [Railway](railway.md) با Redeploy، و [Linux VPS](linux-vps.md)/[Windows Server](windows-server.md) با `docker compose up -d --build`.
- بکاپ داده‌ها هم سمت origin هست: Volume با مسیر `/var/lib/pasarguard`. روی VPS/Windows:

```bash
docker run --rm -v jinx-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/pasarguard-backup.tar.gz -C /data .
```

- چیزی که سمت Cloudflare ارزش نگه داشتن داره، **خود دامنه و تنظیماتشه**: رکوردهای DNS، حالت SSL، قانون‌های Cache Bypass و Tunnel. اگه origin رو عوض کنی (مثلاً مهاجرت Railway به VPS) و همون دامنه رو نگه داری، فقط مقصد DNS/Tunnel عوض می‌شه و لینک اشتراک کاربرها ثابت می‌مونه. مسیر مهاجرت توی [railway.md](railway.md) اومده.

---

## عیب‌یابی

| مشکل | علت احتمالی | راه حل |
|---|---|---|
| خطای **522** (Connection timed out) | Cloudflare به origin نمی‌رسه: آی‌پی/رکورد اشتباه، سرور خاموش، فایروال | رکورد A/AAAA یا CNAME رو چک کن؛ مطمئن شو origin مستقیم جواب می‌ده و پورت `443` (یا Tunnel) باز/فعاله |
| خطای **525** (SSL handshake failed) | دست‌دادن TLS بین Cloudflare و origin خرابه | گواهی و تنظیم TLS روی origin رو چک کن؛ ریورس‌پروکسی باید روی `443` با TLS جواب بده |
| خطای **526** (Invalid SSL certificate) | حالت Full (Strict) هست ولی گواهی origin معتبر نیست/منقضیه/برای دامنه‌ی دیگه‌ست | گواهی معتبر روی origin نصب کن: Let's Encrypt با Caddy/certbot، گواهی Railway، یا Cloudflare Origin Certificate |
| پنل باز می‌شه ولی کانفیگ وصل نمی‌شه | WebSockets خاموشه یا Upgrade رد نمی‌شه | **Network → WebSockets** رو روشن کن؛ تنظیم ریورس‌پروکسی origin رو طبق راهنمای همون پلتفرم چک کن |
| کانفیگ‌ها خالی‌ان | `PUBLIC_DOMAIN` با هاست‌نیم Cloudflare یکی نیست | `PUBLIC_DOMAIN` رو بدون `https://` دقیقاً هاست‌نیم Cloudflare بذار و سرویس رو ری‌استارت/Redeploy کن |
| صفحه‌ی اشتراک/API قدیمی میاد | کش Cloudflare | قانون Cache Bypass برای `/dashboard/*`، `/api/*`، `/sub/*` و `/jinx/*` رو چک کن؛ کش رو Purge کن |
| خطای 502 از سمت origin | JinX هنوز بالا نیومده یا کرش کرده | صبر کن آماده‌سازی تموم بشه؛ `https://YOUR_DOMAIN/healthz` و آمار زنده‌ی پنل و لاگ‌های origin رو ببین |
| داده‌ها بعد از Redeploy پاک شدن | Volume روی origin وصل نبوده | این مشکل سمت origin هست، نه Cloudflare؛ Volume روی `/var/lib/pasarguard` رو طبق راهنمای پلتفرمت درست کن و از بکاپ برگردون |
| لوکیشن join نمی‌شه | TCP `62050` پشت پروکسی Cloudflare رفته | پورت `62050` رو مستقیم نگه دار (بدون پروکسی نارنجی) یا Spectrum بگیر؛ `JINX_CODE` و دامنه‌ی نود رو هم چک کن |
| روی یک اپراتور ایران وصل نمی‌شه، روی دیگری می‌شه | فیلترینگ/اختلال آی‌پی‌های Cloudflare روی اون اپراتور | کانفیگ‌های Shield و آی‌پی تمیز رو تست کن؛ برای هر اپراتور جدا بررسی کن |
| دامنه‌ی Railway ساخته نمی‌شه | — | مشکل سمت Railway هست؛ [railway.md](railway.md) رو ببین |

---

## نیاز به تست زنده روی Cloudflare

این موارد باید روی یک حساب و دامنه‌ی واقعی Cloudflare تست و تأیید بشن:

- جای دقیق گزینه‌ها توی داشبورد فعلی Cloudflare: **SSL/TLS → Full (Strict)**، **Network → WebSockets** و **Caching → Cache Rules** (ممکنه بین پلن‌ها و نسخه‌های داشبورد فرق کنه).
- کار کردن Cache Bypass روی مسیرهای `/dashboard/*`، `/api/*`، `/sub/*`، `/jinx/*` و مسیرهای واقعی کانفیگ JinX.
- اتصال WebSocket کانفیگ‌ها از مسیر پروکسی Cloudflare و از مسیر Tunnel، با تست واقعی روی v2rayNG/V2Box.
- رفتار Full (Strict) با هر origin: دامنه‌ی Railway، گواهی Caddy/certbot روی VPS و گواهی Origin روی Windows.
- ساخت Tunnel و Public Hostname به `http://localhost:8080` روی VPS و Windows و پایداری `cloudflared` به‌عنوان سرویس.
- وضعیت فیلترینگ آی‌پی‌های Cloudflare روی اپراتورهای ایران در زمان استفاده‌ی تو — این مورد ذاتاً متغیره و فقط با تست روی همون اپراتور معلوم می‌شه.

</div>

---

<div align="center">

**همکاری سوپر جینکس با محمدصادق افغان**

پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)

</div>
