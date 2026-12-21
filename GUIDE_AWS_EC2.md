# نصب سـوپـر جـینکـس روی AWS EC2 و Ubuntu

این راهنما برای یک نمونه EC2 با Ubuntu 22.04 یا 24.04 نوشته شده است. دستورات را با کاربری که دسترسی `sudo` دارد اجرا کنید. آدرس دامنه، نام مخزن و کلیدهای واقعی باید با مقادیر خودتان جایگزین شوند.

## ۱. ساخت Instance و شبکه

1. در AWS یک EC2 Instance لینوکسی بسازید و یک Security Group اختصاصی انتخاب کنید.
2. فقط پورت SSH را از IP مدیریتی خودتان مجاز کنید؛ `0.0.0.0/0` برای SSH انتخاب مناسبی نیست.
3. پورت‌های ورودی TCP `80` و `443` را برای وب‌سایت و HTTPS باز کنید.
4. برای رلهٔ واقعی، قوانین خروجی TCP را مطابق مقصدها و سیاست شبکهٔ سرویس خود بررسی کنید.
5. در صورت نیاز به IP ثابت، Elastic IP را به Instance متصل کنید و DNS دامنه را به آن اشاره دهید.

## ۲. نصب سیستم و Python

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y git curl ca-certificates python3 python3-venv python3-pip
python3 --version
```

Python 3.11 یا جدیدتر توصیه می‌شود.

## ۳. ساخت کاربر محدود سرویس و دریافت سورس

```bash
sudo adduser --system --group --home /var/lib/super-jinx super-jinx
sudo mkdir -p /opt/super-jinx /var/lib/super-jinx
sudo chown -R super-jinx:super-jinx /opt/super-jinx /var/lib/super-jinx
sudo -u super-jinx git clone https://github.com/OWNER/REPOSITORY.git /opt/super-jinx
sudo -u super-jinx python3 -m venv /opt/super-jinx/.venv
sudo -u super-jinx /opt/super-jinx/.venv/bin/python -m pip install --upgrade pip
sudo -u super-jinx /opt/super-jinx/.venv/bin/pip install -r /opt/super-jinx/requirements.txt
```

برای مخزن خصوصی، از SSH deploy key یا روش امن GitHub استفاده کنید؛ توکن را داخل URL یا history ترمینال قرار ندهید.

## ۴. تنظیم اعتبارنامه و Secret

```bash
sudo install -d -m 700 /etc/super-jinx
SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')
sudo sh -c 'umask 077; cat > /etc/super-jinx/super-jinx.env' <<EOF
ADMIN_USERNAME=Admin
ADMIN_PASSWORD=Admin
SECRET_KEY=$SECRET
DATA_DIR=/var/lib/super-jinx
ENABLE_XHTTP_QUICK_CREATE=false
EOF
sudo chmod 600 /etc/super-jinx/super-jinx.env
```

ورود اولیه `Admin / Admin` است. رمز را بلافاصله پس از اولین ورود عوض کنید؛ سرور را با همین اعتبارنامه در دسترس اینترنت عمومی نگذارید. فایل `super-jinx.env` حاوی کلید محرمانه است و نباید به GitHub ارسال شود.

## ۵. سرویس systemd

فایل سرویس را بسازید: `/etc/systemd/system/super-jinx.service`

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
ExecStart=/opt/super-jinx/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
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

فعال‌سازی و بررسی: 

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now super-jinx
sudo systemctl status super-jinx
sudo journalctl -u super-jinx -f
```

یک Worker را نگه دارید؛ وضعیت و شمارنده‌های فعلی در حافظهٔ پردازش نگهداری می‌شوند و فایل JSON برای چند Worker دیتابیس همگام‌شده نیست.

## ۶. HTTPS با Caddy

Caddy را از مخزن رسمی سیستم‌عامل نصب کنید و `/etc/caddy/Caddyfile` را تنظیم کنید: 

```caddy
vpn.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

نام دامنه را جایگزین کنید و سپس: 

```bash
sudo systemctl reload caddy
```

برنامه فقط روی loopback گوش می‌دهد؛ پورت `8000` را در Security Group عمومی نکنید. Caddy باید درخواست‌های WebSocket و جریان SSE را بدون buffering غیرضروری به برنامه برساند.

## ۷. فایروال میزبان

```bash
sudo apt install -y ufw
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

قبل از فعال‌کردن UFW مطمئن شوید پورت SSH مورد استفاده مجاز است. Security Group در AWS و فایروال خود Ubuntu هر دو باید با هم سازگار باشند.

## ۸. آزمون پس از استقرار

1. `https://vpn.example.com/health` باید پاسخ سالم بدهد.
2. صفحهٔ `/login` را باز کنید و با اعتبارنامهٔ اولیه وارد شوید.
3. نام کاربری/رمز را تغییر دهید و نشست را دوباره آزمایش کنید.
4. یک کانفیگ و یک گروه اشتراک بسازید.
5. اتصال واقعی VLESS/WS را با کلاینت سازگار و انتقال داده بررسی کنید.
6. رویدادهای آمار زنده را در داشبورد بررسی کنید.
7. سرویس را Restart کنید و ماندگاری state در `/var/lib/super-jinx` را آزمایش کنید.

## ۹. بکاپ و بروزرسانی

قبل از بروزرسانی: 

```bash
sudo tar -czf /var/backups/super-jinx-$(date +%F-%H%M).tar.gz -C /var/lib super-jinx
```

بروزرسانی: 

```bash
sudo systemctl stop super-jinx
sudo -u super-jinx git -C /opt/super-jinx pull --ff-only
sudo -u super-jinx /opt/super-jinx/.venv/bin/pip install -r /opt/super-jinx/requirements.txt
sudo systemctl start super-jinx
sudo journalctl -u super-jinx -n 100 --no-pager
```

## محدودیت‌ها و نکات عملیاتی

- این برنامه با یک پردازش و فایل state محلی طراحی شده است؛ چند نمونهٔ همزمان نیازمند پایگاه دادهٔ اشتراکی است.
- داشبورد زنده از SSE استفاده می‌کند؛ در صورت قطع SSE، مرورگر به درخواست‌های دوره‌ای پشتیبان برمی‌گردد.
- برچسب کشور در کانفیگ‌ها مسیر واقعی ترافیک خروجی را تغییر نمی‌دهد.
- هر نوع محدودیت شبکه، مجوز ارائه‌دهندهٔ VPS و قوانین محلی باید پیش از فعال‌سازی بررسی شود.
