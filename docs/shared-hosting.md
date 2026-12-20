<div dir="rtl">

# چک‌لیست هاست اشتراکی برای JinX v1.0

[← برگشت به README](../README.md) · [Linux VPS](linux-vps.md) · [Railway](railway.md) · [Cloudflare](cloudflare.md)


> ⚠️ صادقانه و مستقیم: JinX یک کانتینر Docker با هسته‌ی Xray است. هاست اشتراکی معمولی (cPanel/PHP/فایل ایستا) **نمی‌تواند** آن را اجرا کند؛ نه Docker دارد، نه فرایند دائمی، نه پورت آزاد. این صفحه برای این است که قبل از خرید، تکلیفت روشن باشد.

## هاست باید همه‌ی این‌ها را داشته باشد
- [ ] اجرای **Docker** یا دست‌کم فرایند دائمی (نه فقط PHP/Node با تایم‌اوت درخواست)
- [ ] باینری هسته‌ی Xray قابل اجرا (لینوکس x86_64 یا arm64)
- [ ] WebSocket و اتصال‌های طولانی بدون قطع‌کردن اجباری
- [ ] ذخیره‌سازی پایدار برای `/var/lib/pasarguard` (دیتابیس و کلیدها)
- [ ] TLS روی 443 با حفظ SNI/Host و ردکردن WebSocket Upgrade
- [ ] رم حداقل حدود ۱ گیگ برای خود سرویس

اگر حتی یکی نیست، JinX روی آن هاست کار نمی‌کند؛ پولت را هدر نده. گزینه‌های واقعی: [Linux VPS](linux-vps.md) (پیشنهادی)، [AWS EC2](aws-ec2.md)، [Windows Server](windows-server.md) یا برای تست [Railway](railway.md) / [Render](render.md).


---

**همکاری سوپر جینکس با محمدصادق افغان** · پشتیبانی اصلی سوپر جینکس: [@Jinx_ad](https://t.me/Jinx_ad) · همکار: [@sadiq_AFG1](https://t.me/sadiq_AFG1) · کانال رسمی: [https://t.me/Super_Jinx](https://t.me/Super_Jinx)
</div>
