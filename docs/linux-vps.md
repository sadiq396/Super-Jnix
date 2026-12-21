<div dir="rtl">

# راهنمای نصب JinX v1.0 روی Linux VPS

[← برگشت به README](../README.md) · [Railway](railway.md) · [Windows Server](windows-server.md) · [Cloudflare](cloudflare.md)

این مسیر پیشنهادی و اصلی برای استفاده‌ی جدی و بلندمدته: یک VPS لینوکسی + Docker + یک ریورس‌پروکسی با TLS (Caddy یا nginx + certbot) یا Cloudflare Tunnel، و در صورت تمایل Cloudflare جلوی دامنه.

JinX یک سرویس Docker یکپارچه‌ست: پنل PasarGuard + هسته‌ی Xray + nginx، همه داخل **یک** کانتینر و روی پورت داخلی `8080`. تو فقط باید ترافیک عمومی `443` با TLS رو به این سرویس برسونی.

پنل بعد از نصب اینجاست:

```text
https://YOUR_DOMAIN/dashboard/
```

---

## پیش‌نیازها

- یک VPS لینوکسی (Ubuntu/Debian توصیه می‌شه) با حداقل حدود ۱ گیگ رم و دسترسی `root` یا کاربر با `sudo`
- یک دامنه (یا ساب‌دامنه) که بتونی DNSش رو تنظیم کنی — مثلاً `panel.example.com`
- رکورد DNS دامنه به آی‌پی VPS اشاره کنه (مستقیم یا از طریق Cloudflare؛ ببین [cloudflare.md](cloudflare.md))
- پورت‌های `80` و `443` روی VPS باز باشن (برای گرفتن گواهی TLS و ترافیک اصلی)
- اپ تست کانفیگ روی گوشی: **v2rayNG** (اندروید) یا **V2Box** (آیفون/اندروید)

> معماری ساده‌ست: اینترنت → پورت `443` با TLS روی ریورس‌پروکسی (Caddy/nginx) → `127.0.0.1:8080` یعنی کانتینر JinX. کانفیگ‌ها روی پورت `443` با TLS و از طریق دامنه‌ی عمومی تو کار می‌کنن، پس ریورس‌پروکسی باید **WebSocket Upgrade** رو رد کنه و **SNI/Host** رو حفظ کنه.

---

## قدم‌به‌قدم: از صفر تا پنل

### ۱) Docker رو نصب کن

روی Ubuntu/Debian:

```bash
curl -fsSL https://get.docker.com | sh
docker --version
docker compose version
```

اگه با کاربر غیر root کار می‌کنی، خودت رو به گروه docker اضافه کن و دوباره لاگین کن:

```bash
sudo usermod -aG docker "$USER"
```

### ۲) پروژه رو بگیر

```bash
git clone https://github.com/Super-Jinx0/Jinx.git
cd Jinx
```

(اگه ریپوی خودت رو Fork کردی، آدرس همون رو بذار.)

توی ریشه‌ی پروژه فایل `docker-compose.yml` هست: یک سرویس به اسم `jinx` که از `.` بیلد می‌شه، پورت `"${JINX_PORT:-8080}:8080"` رو منتشر می‌کنه، Volume به اسم `jinx-data` رو روی `/var/lib/pasarguard` سوار می‌کنه، متغیرها رو از `.env` می‌خونه و `restart: unless-stopped` داره.

### ۳) فایل `.env` رو بساز

```bash
cp .env.example .env
nano .env
```

مقادیر رو این‌طوری تنظیم کن (دامنه‌ی خودت رو بذار):

```text
PUBLIC_DOMAIN=panel.example.com
CONFIG_TITLE=Super JinX
DEMO_RESELLER=off
JINX_PORT=8080
```

جدول کامل متغیرها پایین‌تر اومده.

### ۴) JinX رو بالا بیار

```bash
docker compose up -d --build
docker compose ps
docker compose logs -f jinx
```

صبر کن تا سرویس بالا بیاد، بعد سلامت‌ش رو روی خود سرور چک کن:

```bash
curl -s http://127.0.0.1:8080/healthz
docker exec super-jinx curl -s 127.0.0.1:8101/jx-status   # وضعیت نگهبان‌ها (فقط داخل سرور)
```

اولی سلامت کلی سرویسه و دومی وضعیت نگهبان‌ها (Guard) رو نشون می‌ده.

> 🚨 داده‌ها داخل Volume به اسم `jinx-data` و روی مسیر `/var/lib/pasarguard` داخل کانتینر ذخیره می‌شن. **اگه این Volume حذف بشه، همه‌ی کاربرها و اشتراک‌ها پاک می‌شن.** هیچ‌وقت `docker compose down -v` نزن مگر اینکه واقعاً بخوای همه‌چیز رو از صفر شروع کنی.

### ۵) ریورس‌پروکسی با TLS بذار جلو

یکی از سه راه زیر رو انتخاب کن. هر سه باید ترافیک `443` با TLS رو به `127.0.0.1:8080` برسونن و WebSocket Upgrade و SNI/Host رو حفظ کنن.

#### راه الف) Caddy — ساده‌ترین، گواهی خودکار

Caddy رو نصب کن، بعد فایل `/etc/caddy/Caddyfile`:

```text
panel.example.com {
    reverse_proxy 127.0.0.1:8080
}
```

بعد:

```bash
sudo systemctl reload caddy
```

Caddy خودش گواهی Let's Encrypt می‌گیره و WebSocket رو هم درست رد می‌کنه. تمام.

#### راه ب) nginx + certbot

اول گواهی بگیر:

```bash
sudo apt update
sudo apt install -y nginx certbot python3-certbot-nginx
sudo certbot --nginx -d panel.example.com
```

بعد بلوک سرور nginx رو این‌طوری کامل کن (معمولاً توی `/etc/nginx/sites-available/default` یا فایل سایت خودت):

```nginx
server {
    listen 443 ssl;
    server_name panel.example.com;

    # مسیرهای گواهی رو certbot خودش اضافه می‌کنه:
    # ssl_certificate     /etc/letsencrypt/live/panel.example.com/fullchain.pem;
    # ssl_certificate_key /etc/letsencrypt/live/panel.example.com/privkey.pem;

    location / {
        proxy_pass http://127.0.0.1:8080;
        proxy_http_version 1.1;

        # WebSocket Upgrade — برای کانفیگ‌ها حیاتی
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";

        # حفظ Host/SNI
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        proxy_read_timeout 86400s;
        proxy_send_timeout 86400s;
    }
}
```

بعد تست و ری‌لود:

```bash
sudo nginx -t && sudo systemctl reload nginx
```

#### راه ج) Cloudflare Tunnel — بدون باز کردن پورت ورودی

اگه نمی‌خوای پورت `443` رو مستقیم روی VPS باز کنی، از Cloudflare Tunnel استفاده کن تا دامنه‌ی Cloudflare به `http://127.0.0.1:8080` وصل بشه. قدم‌هاش توی [راهنمای Cloudflare](cloudflare.md) اومده. در این حالت هم `PUBLIC_DOMAIN` همون هاست‌نیم Cloudflare هست.

### ۶) فایروال رو تنظیم کن

اگه `ufw` فعاله:

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

پورت `8080` رو لازم نیست به اینترنت باز کنی؛ ریورس‌پروکسی از داخل سرور بهش وصل می‌شه. (اگه موقتاً برای تست بازش کردی، بعدش ببندش.)

### ۷) وارد پنل شو

```text
https://YOUR_DOMAIN/dashboard/
```

- دفعه‌ی اول ممکنه صفحه‌ی «در حال آماده شدن» JinX رو ببینی؛ صبر کن تا خودش وارد پنل بشه.
- ورود اول: نام کاربری `Admin` و رمز `Admin`.
- 🔐 **بلافاصله بعد از اولین ورود، رمز رو عوض کن.**
- مطمئن شو `DEMO_RESELLER=off` هست تا نماینده‌ی دمو فعال نمونه.

### ۸) اولین اشتراک رو بساز و تست کن

هر اشتراک JinX **۲۰ کانفیگ** داره: ۱۴ کانفیگ اصلی + ۶ کانفیگ Shield، همه روی پورت `443` با TLS و از طریق دامنه‌ی عمومی تو.

1. توی پنل، از منو برو به **«ساخت اشتراک»**.
2. **ساخت تکی:** اطلاعات یک اشتراک رو وارد کن و بساز.
3. **ساخت گروهی:** با دکمه‌ی ساخت گروهی، با یک کلیک **۱۰ اشتراک یکجا** ساخته می‌شن.
4. لینک اشتراک رو کپی کن و توی **v2rayNG** یا **V2Box** روی گوشی Import کن (از کلیپ‌بورد یا QR).
5. یکی از ۲۰ کانفیگ رو انتخاب کن، وصل شو و یک سایت رو باز کن.
6. بقیه‌ی کانفیگ‌ها (مخصوصاً Shieldها) رو هم تست کن تا بدونی روی اپراتور تو کدوم بهتره.

---

## متغیرهای محیطی (`.env`)

| متغیر | مثال | توضیح |
|---|---|---|
| `PUBLIC_DOMAIN` | `panel.example.com` | دامنه‌ی عمومی، **بدون** `https://`. کانفیگ‌ها با همین دامنه روی `443` با TLS ساخته می‌شن. اگه Cloudflare جلوست، هاست‌نیم Cloudflare رو بذار |
| `CONFIG_TITLE` | `Super JinX` | اسم گروه ساب و عنوان روی کانفیگ‌ها (اختیاری؛ از پنل هم قابل تغییره: منوی «اسم گروه ساب»، و مقدار پنل اولویت داره) |
| `DEMO_RESELLER` | `off` | نماینده‌ی دمو رو خاموش می‌کنه؛ برای استفاده‌ی واقعی `off` باشه |
| `JINX_PORT` | `8080` | پورت روی خود VPS که به پورت داخلی `8080` کانتینر وصل می‌شه (`"${JINX_PORT:-8080}:8080"`) |
| `JINX_MODE` | `node` | فقط برای لوکیشن اضافه؛ برای سرویس اصلی نذار |
| `JINX_CODE` | کد از پنل | فقط برای لوکیشن اضافه، از صفحه‌ی Locations پنل اصلی |
| `JINX_LOCATION` | `Germany` | اسم لوکیشن (اختیاری، فقط برای نود) |

بعد از تغییر `.env` سرویس رو دوباره بالا بیار:

```bash
docker compose up -d
```

---

## لوکیشن اضافه (اختیاری)

برای لوکیشن دوم، روی یک VPS دیگه (یا همون سرور با سرویس جدا) همون پروژه رو با این متغیرها بالا بیار:

```text
JINX_MODE=node
JINX_CODE=<کدی که از صفحه‌ی Locations پنل اصلی گرفتی>
JINX_LOCATION=<اسم لوکیشن>
PUBLIC_DOMAIN=<دامنه‌ی خود لوکیشن>
```

شرایط لوکیشن:

- به **دامنه‌ی خودش** نیاز داره که به پورت `8080` سرویس نود برسه (مثل سرویس اصلی، با ریورس‌پروکسی TLS روی `443`).
- هسته‌ی نود باید از بیرون با یک **پورت TCP عمومی `62050`** قابل دسترس باشه؛ یعنی این پورت رو روی VPS باز کن و به سرویس نود برسون:

```bash
sudo ufw allow 62050/tcp
```

- Volume لوکیشن هم مثل اصلی باید روی `/var/lib/pasarguard` پایدار بمونه.

> نکته: پورت TCP `62050` لوکیشن از پروکسی Cloudflare رد نمی‌شه؛ مستقیم بمونه ([cloudflare.md](cloudflare.md)).

---

## آپدیت کردن

```bash
cd Jinx
git pull
docker compose up -d --build
docker compose logs -f jinx
```

بعد از آپدیت، پنل و یک کانفیگ رو تست کن. تا وقتی Volume `jinx-data` سر جاشه، داده‌ها پاک نمی‌شن. قبل از آپدیت‌های بزرگ، بکاپ بگیر (بخش بعدی).

---

## بکاپ و برگردوندن بکاپ

داده‌ها توی Volume به اسم `jinx-data` هستن. بکاپ گرفتن:

```bash
docker run --rm -v jinx-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/pasarguard-backup-$(date +%F).tar.gz -C /data .
ls -lh pasarguard-backup-*.tar.gz
```

فایل بکاپ رو یک جای امن بیرون از سرور نگه دار.

برگردوندن بکاپ (مثلاً روی سرور جدید، یا مهاجرت از Railway):

```bash
docker compose down
docker run --rm -v jinx-data:/data -v "$PWD":/backup alpine \
  sh -c "cd /data && tar xzf /backup/pasarguard-backup.tar.gz"
docker compose up -d
```

> ✅ اگه داده‌های `/var/lib/pasarguard` درست برگردونده بشن، کاربرها، اشتراک‌ها و مسیرهای کانفیگ سر جاشون می‌مونن. اگه دامنه عوض بشه لینک اشتراک‌ها عوض می‌شن؛ با نگه داشتن همون دامنه روی Cloudflare، کاربرها تغییری حس نمی‌کنن. مسیر کامل مهاجرت از Railway توی [railway.md](railway.md) اومده.

نکته: اسم واقعی Volume ممکنه پیشوند اسم پروژه رو داشته باشه (مثلاً `jinx_jinx-data`). با این دستور اسم دقیق رو ببین:

```bash
docker volume ls
```

---

## عیب‌یابی

| مشکل | علت احتمالی | راه حل |
|---|---|---|
| پنل روی دامنه باز نمی‌شه ولی روی سرور `curl 127.0.0.1:8080/healthz` جواب می‌ده | ریورس‌پروکسی/DNS/TLS | رکورد DNS، وضعیت Caddy/nginx و گواهی رو چک کن؛ `sudo nginx -t` یا لاگ Caddy |
| خطای 502 | کانتینر هنوز بالا نیومده یا کرش کرده | `docker compose ps` و `docker compose logs -f jinx`؛ صبر کن صفحه‌ی آماده‌سازی تموم بشه؛ آمار زنده‌ی پنل رو چک کن |
| صفحه‌ی «آماده شدن» مونده | بوت اول طول می‌کشه یا خطا داره | چند دقیقه صبر کن؛ لاگ‌ها و `http://127.0.0.1:8080/healthz` رو روی سرور ببین |
| بعد از آپدیت/ری‌استارت کاربرها پاک شدن | Volume حذف شده (`down -v`) یا مسیر اشتباه | Volume `jinx-data` روی `/var/lib/pasarguard` باید بمونه؛ از بکاپ برگردون |
| کانفیگ‌ها خالی‌ان | `PUBLIC_DOMAIN` تنظیم نشده/اشتباهه | توی `.env` بدون `https://` و دقیقاً دامنه‌ی عمومی رو بذار، بعد `docker compose up -d` |
| کانفیگ وصل نمی‌شه ولی پنل باز می‌شه | WebSocket Upgrade یا Host/SNI توی ریورس‌پروکسی رد نمی‌شه | هدرهای `Upgrade`/`Connection` و `Host` رو طبق مثال nginx چک کن؛ با Caddy این‌ها خودکارن |
| گواهی TLS گرفته نمی‌شه | DNS هنوز به VPS اشاره نمی‌کنه یا پورت `80` بسته‌ست | رکورد DNS رو چک کن، پورت‌های `80`/`443` رو باز کن، دوباره تلاش کن |
| لوکیشن join نمی‌شه | `JINX_CODE` اشتباه، دامنه‌ی لوکیشن یا پورت `62050` بسته | کد رو از صفحه‌ی Locations دوباره بگیر؛ دامنه‌ی نود و باز بودن TCP `62050` رو چک کن |
| Cloudflare خطای 522/525/526 می‌ده | DNS/SSL بین Cloudflare و VPS | [cloudflare.md](cloudflare.md): حالت **Full (Strict)** و گواهی معتبر روی origin |
| دامنه‌ی Railway ساخته نمی‌شه | — | این مشکل مخصوص Railway هست؛ [railway.md](railway.md) رو ببین |

---

## نیاز به تست زنده روی Linux VPS

این موارد باید روی یک VPS واقعی تست و تأیید بشن:

- نصب Docker با اسکریپت `get.docker.com` روی توزیع و نسخه‌ی دقیق VPS تو و وجود `docker compose` (پلاگین) بعد از نصب.
- اسم واقعی Volume ساخته‌شده توسط Compose (با یا بدون پیشوند اسم پروژه) برای دستورهای بکاپ/برگردوندن.
- گرفتن گواهی Let's Encrypt با Caddy و با nginx+certbot روی دامنه‌ی واقعی، و تمدید خودکارش.
- رد شدن WebSocket و حفظ SNI/Host از ریورس‌پروکسی انتخابی تو با کانفیگ واقعی روی v2rayNG/V2Box.
- باز بودن و رسیدن پورت TCP `62050` برای لوکیشن از بیرون سرور.
- رفتار فایروال ارائه‌دهنده‌ی VPS (بعضی‌ها فایروال جدا از `ufw` دارن که باید از پنل خودشون باز بشه).

</div>

---

<div align="center">

**همکاری سوپر جینکس با محمدصادق افغان**

پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)

</div>
