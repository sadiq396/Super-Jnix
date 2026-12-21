# نصب سـوپـر جـینکـس روی VPS و سرور اختصاصی Linux

<sup>[بازگشت به فهرست پلتفرم‌ها](DEPLOYMENT.md) · [نصب عمومی](INSTALL.md)</sup>

این روش گزینهٔ پیشنهادی برای اجرای دائمی پنل و رلهٔ VLESS است؛ چون کنترل بیشتری روی سرویس، فایروال، TCP خروجی، پراکسی معکوس و ذخیره‌سازی پایدار دارید.

## ۱. آماده‌سازی سرور

راهنما برای Ubuntu/Debian نوشته شده است. با کاربر دارای دسترسی `sudo` وارد سرور شوید:

```bash
sudo apt update
sudo apt install -y git python3.11 python3.11-venv python3-pip
```

اگر مخزن توزیع شما Python 3.11 را ارائه نمی‌کند، از روش رسمی و معتبر همان توزیع برای نصب آن استفاده کنید.

## ۲. ایجاد کاربر سرویس و دریافت پروژه

```bash
sudo adduser --system --group --home /var/lib/super-jinx super-jinx
sudo mkdir -p /opt/super-jinx /var/lib/super-jinx
sudo chown super-jinx:super-jinx /opt/super-jinx /var/lib/super-jinx
sudo -u super-jinx git clone https://github.com/OWNER/REPOSITORY.git /opt/super-jinx
sudo -u super-jinx python3.11 -m venv /opt/super-jinx/.venv
sudo -u super-jinx /opt/super-jinx/.venv/bin/python -m pip install --upgrade pip
sudo -u super-jinx /opt/super-jinx/.venv/bin/pip install -r /opt/super-jinx/requirements.txt
```

اگر مخزن خصوصی است، `OWNER/REPOSITORY` را با نشانی واقعی مخزن خود جایگزین کنید. برای مخزن خصوصی، دریافت کد را با روش امن احراز هویت GitHub انجام دهید؛ توکن را داخل URL یا دستور قابل مشاهده در History قرار ندهید.

## ۳. ساخت فایل محرمانهٔ محیطی

```bash
sudo install -d -m 700 /etc/super-jinx
sudo sh -c 'umask 077; cat > /etc/super-jinx/super-jinx.env' <<'EOF'
# ورود اولیهٔ نسخهٔ تازه: Admin / Admin؛ قبل از عمومی‌کردن حتماً عوض کنید.
ADMIN_USERNAME=Admin
ADMIN_PASSWORD=Admin
SECRET_KEY=REPLACE_WITH_RANDOM_SECRET
DATA_DIR=/var/lib/super-jinx
ENABLE_XHTTP_QUICK_CREATE=false
EOF
sudo chmod 600 /etc/super-jinx/super-jinx.env
```

مقادیر `Admin` فقط برای ورود اولیه هستند؛ پیش از دسترسی عمومی، نام کاربری و رمز قوی و اختصاصی جایگزین کنید. `SECRET_KEY` باید تصادفی باشد؛ برای تولید آن می‌توانید روی یک ترمینال امن اجرا کنید:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(48))'
```

**ورود اولیه:** اگر متغیرهای `ADMIN_USERNAME` و `ADMIN_PASSWORD` را تنظیم نکنید، در نصب تازه هر دو مقدار `Admin` خواهند بود. پس از اولین ورود، اعتبارنامه را تغییر دهید و سرویس عمومی را با `Admin / Admin` در دسترس قرار ندهید. فایل وضعیت قبلی، اعتبارنامهٔ ذخیره‌شده را حفظ می‌کند.

## ۴. ساخت سرویس دائمی systemd

فایل سرویس را ایجاد کنید:

```bash
sudo nano /etc/systemd/system/super-jinx.service
```

محتوا:

```ini
[Unit]
Description=سـوپـر جـینکـس application
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=super-jinx
Group=super-jinx
WorkingDirectory=/opt/super-jinx
EnvironmentFile=/etc/super-jinx/super-jinx.env
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/super-jinx/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=always
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=full
ReadWritePaths=/var/lib/super-jinx

[Install]
WantedBy=multi-user.target
```

سپس:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now super-jinx
sudo systemctl status super-jinx
```

برای دیدن لاگ زنده:

```bash
sudo journalctl -u super-jinx -f
```

## ۵. اتصال دامنه و فعال‌سازی HTTPS

یک رکورد DNS برای دامنهٔ خود به IP سرور بسازید. سپس از Caddy یا Nginx به‌عنوان پراکسی معکوس استفاده کنید. نمونهٔ سادهٔ Caddy:

طبق [راهنمای رسمی نصب Caddy روی Debian/Ubuntu](https://caddyserver.com/docs/install) آن را نصب کنید. سپس فایل پیکربندی را باز کنید:

```bash
sudo nano /etc/caddy/Caddyfile
```

```caddy
vpn.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

نام دامنه را عوض کنید و Caddy را بارگذاری مجدد کنید:

```bash
sudo systemctl reload caddy
```

Caddy به‌صورت خودکار WebSocket Upgrade را در پراکسی معکوس پشتیبانی می‌کند. پورت ۸۰۰۰ را عمومی نکنید؛ برنامه فقط روی `127.0.0.1` گوش می‌دهد و HTTPS از طریق پراکسی منتشر می‌شود.

## ۶. تنظیم فایروال

نمونه با UFW؛ پورت SSH واقعی سرور را حفظ کنید:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

رله برای اتصال به مقصد اینترنتی به TCP خروجی نیاز دارد. سیاست‌های شبکه یا فایروال ارائه‌دهنده نباید این ترافیک را ناخواسته مسدود کنند.

## ۷. آزمون سرویس و تونل

۱. نشانی `https://vpn.example.com/health` را باز کنید و پاسخ سالم را بررسی کنید.
۲. به `https://vpn.example.com/login` بروید.
۳. یک گروه و لینک جدید ایجاد کنید.
۴. لینک را در کلاینت سازگار وارد کنید و واقعاً متصل شوید.
۵. مقداری داده منتقل کنید و شمارنده‌های Relay را در پنل بررسی کنید.
۶. سرویس را Restart کنید و مطمئن شوید داده‌ها و تنظیمات باقی مانده‌اند:

```bash
sudo systemctl restart super-jinx
sudo systemctl status super-jinx
```

## ۸. به‌روزرسانی امن

پیش از به‌روزرسانی از پوشهٔ `/var/lib/super-jinx` نسخهٔ پشتیبان بگیرید. سپس:

```bash
sudo systemctl stop super-jinx
sudo -u super-jinx git -C /opt/super-jinx pull --ff-only
sudo -u super-jinx /opt/super-jinx/.venv/bin/pip install -r /opt/super-jinx/requirements.txt
sudo systemctl start super-jinx
sudo journalctl -u super-jinx -n 100 --no-pager
```

پس از هر به‌روزرسانی، `/health` و اتصال واقعی یک کلاینت را آزمایش کنید.

## نکات مهم

- یک فرایند فعال برنامه برای هر پوشهٔ داده استفاده کنید؛ اجرای چند Replica با فایل JSON محلی به همگام‌سازی و پایگاه دادهٔ مناسب نیاز دارد.
- `DATA_DIR` باید قابل نوشتن توسط کاربر `super-jinx` باشد.
- تغییر نام دامنه ممکن است نیازمند تولید دوبارهٔ لینک‌های کانفیگ باشد.
- برای پینگ واقعی تونل، سنجش داخل کلاینت لازم است؛ `/api/ping` فقط RTT مرورگر تا پنل را اندازه می‌گیرد.
