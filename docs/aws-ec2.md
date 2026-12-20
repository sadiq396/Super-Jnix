<div dir="rtl">

# راهنمای نصب JinX v1.0 روی AWS EC2

[← برگشت به README](../README.md) · [Linux VPS](linux-vps.md) · [Railway](railway.md) · [Cloudflare](cloudflare.md)


EC2 مثل یک VPS لینوکسی معمولیه؛ نصب JinX روش دقیقاً مسیر [Linux VPS](linux-vps.md) است. این راهنما فقط بخش‌های مخصوص آمازون را می‌گوید.

## ساخت نمونه (Instance)
1. در کنسول AWS برو **EC2 → Launch instance**؛ ایمیج **Ubuntu 24.04** و نوع حداقل **t3.small** (۲ گیگ رم) انتخاب کن؛ t3.micro با ۱ گیگ رم برای تست کافی است ولی زیر بار کاربر کند می‌شود.
2. یک **Key pair** بساز و فایل `.pem` را نگه دار؛ بدون آن SSH نمی‌توانی بزنی.
3. **Security Group**: ورودی‌ها را فقط این‌ها بگذار: `22` (فقط آی‌پی خودت)، `80` و `443` (از همه). پورت `8080` را عمومی نکن؛ JinX پشت ریورس‌پروکسی روی 443 است. اگر لوکیشن اضافه می‌کنی، پورت TCP آن (62050) هم باید باز باشد.
4. دیسک حداقل ۲۰ گیگ gp3 بگیر تا Volume پنل و پشتیبان‌ها جا داشته باشند.

## بعد از ساخت
```bash
ssh -i key.pem ubuntu@PUBLIC_IP
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker "$USER"   # بعدش یک بار خارج و وارد شو
git clone https://github.com/Super-Jinx0/Jinx.git && cd Jinx
cp .env.example .env   # PUBLIC_DOMAIN را بگذار
docker compose up -d --build
```
بعد ریورس‌پروکسی و TLS را طبق [Linux VPS](linux-vps.md) یا [Cloudflare](cloudflare.md) کامل کن. ورود اول: `Admin` / `Admin` — **همان لحظه رمز را عوض کن**.

## نکته‌های آمازون
- آی‌پی عمومی EC2 با ری‌استارت عوض می‌شود؛ برای دامنه‌ی ثابت **Elastic IP** بگیر و DNS را به آن وصل کن.
- هزینه‌ی ترافیک خروجی (Data Transfer Out) در AWS جداست و برای VPN می‌تواند گران شود؛ قبل از فروش اشتراک، تعرفه‌ی منطقه‌ات را چک کن.
- پشتیبان: از بخش «پشتیبان‌گیری» پنل فایل بگیر و بیرون از EC2 نگه دار؛ Snapshot دیسک هم گزینه‌ی دوم است ([backup-restore.md](backup-restore.md)).


---

**همکاری سوپر جینکس با محمدصادق افغان** · پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)
</div>
