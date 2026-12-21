# استقرار سـوپـر جـینکـس روی Render

<sup>[بازگشت به فهرست استقرار](DEPLOYMENT.md) · [راهنمای رسمی FastAPI](https://render.com/docs/deploy-fastapi) · [WebSocket](https://render.com/docs/websocket)</sup>

این راهنما استقرار سورس FastAPI را توضیح می‌دهد. Render از WebSocket ورودی پشتیبانی می‌کند؛ بااین‌حال، Deploy موفق پنل به معنی اثبات تونل کامل و پایداری آن در همهٔ پلن‌ها نیست. مسیر VLESS/WS، TCP خروجی، اتصال مجدد و شمارنده‌های Relay را با کلاینت واقعی آزمایش کنید.

## ۱. پیش‌نیاز

- مخزن سـوپـر جـینکـس باید در GitHub و در دسترس حساب Render باشد.
- فایل‌های `main.py` و `requirements.txt` باید در ریشهٔ مخزن باشند.
- برای استفادهٔ دائمی، پلن مناسب و محل ذخیره‌سازی پایدار را از قبل انتخاب کنید.

## ۲. ساخت Web Service

۱. وارد [داشبورد Render](https://dashboard.render.com/) شوید.
۲. روی **New +** بزنید و **Web Service** را انتخاب کنید.
۳. مخزن GitHub حاوی سـوپـر جـینکـس را متصل کنید و Branch موردنظر، معمولاً `main`، را انتخاب کنید.
۴. تنظیمات زیر را وارد کنید:

| گزینه | مقدار |
|---|---|
| Language | `Python 3` |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |

۵. یک Region نزدیک کاربران انتخاب کنید.
۶. در Advanced، Health Check Path را روی `/health` قرار دهید و سرویس را بسازید.

Render پورت ورودی را از متغیر `PORT` فراهم می‌کند؛ برنامه باید روی `0.0.0.0` گوش کند، نه فقط `127.0.0.1`.

## ۳. متغیرهای محرمانه

در سرویس به **Environment → Add Environment Variable** بروید و این متغیرها را تنظیم کنید:

| نام | مقدار |
|---|---|
| `ADMIN_USERNAME` | نام کاربری قوی و اختصاصی |
| `ADMIN_PASSWORD` | رمز طولانی و یکتا |
| `SECRET_KEY` | کلید تصادفی بلند |
| `ENABLE_XHTTP_QUICK_CREATE` | `false` تا زمان آزمون واقعی |
| `DATA_DIR` | فقط مسیر Mount واقعی دیسک پایدار |

در نصب تازه، اگر دو متغیر ورود اصلاً تنظیم نشده باشند، پیش‌فرض هر دو `Admin` است. پیش از عمومی‌کردن سرویس حتماً عوضشان کنید؛ اطلاعات محرمانه را در GitHub قرار ندهید.

## ۴. ذخیره‌سازی و پلن رایگان

- فایل‌سیستم سرویس‌های Render موقتی است؛ تغییرات محلی با Restart، Deploy یا Spin-down از بین می‌روند.
- سرویس رایگان Web Service پس از ۱۵ دقیقه بدون ترافیک ورودی HTTP یا پیام WebSocket به خواب می‌رود و بیدارشدن مجدد می‌تواند حدود یک دقیقه طول بکشد.
- پلن رایگان Persistent Disk ندارد. در صورت نیاز به فایل پایدار، از پلنی استفاده کنید که Persistent Disk ارائه می‌کند و مسیر Mount واقعی را در `DATA_DIR` قرار دهید.
- تنظیم `DATA_DIR` بدون اتصال دیسک، ذخیره‌سازی پایدار ایجاد نمی‌کند.

## ۵. دامنه و WebSocket

۱. پس از Deploy، دامنهٔ `onrender.com` را از داشبورد باز کنید یا Custom Domain اضافه کنید.
۲. مسیر `https://نام-سرویس.onrender.com/health` را بررسی کنید.
۳. مطمئن شوید لینک کلاینت از `wss://` و پورت HTTPS استفاده می‌کند.
۴. برای WebSocketهای طولانی، keepalive و reconnect کلاینت باید درست عمل کند. Deploy یا تعویض Instance می‌تواند اتصال باز را قطع کند.

## ۶. آزمایش نهایی

۱. `/health` باید پاسخ سالم بدهد.
۲. `/login` و ورود مدیر را بررسی کنید.
۳. یک اشتراک آزمایشی بسازید و آن را به کلاینت واقعی بدهید.
۴. اتصال VLESS/WS برقرار کنید و داده منتقل کنید.
۵. افزایش شمارنده‌های Relay را بررسی کنید؛ پینگ HTTP پنل معادل پینگ داخل تونل نیست.
۶. Deploy/Restart را آزمایش کنید و ماندگاری داده را بررسی کنید.

## ۷. چه زمانی Render مناسب نیست؟

برای تونل طولانی‌مدت و قابل‌کنترل، به‌خصوص در پلن رایگان، محدودیت خواب، فایل‌سیستم موقت و چرخهٔ تعویض Instance را در نظر بگیرید. VPS لینوکس برای هستهٔ تونل کنترل بیشتری می‌دهد.

## منابع رسمی

- [استقرار FastAPI](https://render.com/docs/deploy-fastapi)
- [Web Service](https://render.com/docs/web-services)
- [محدودیت‌های پلن رایگان](https://render.com/docs/free)
- [WebSocket در Render](https://render.com/docs/websocket)
