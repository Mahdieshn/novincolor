# CI/CD نوین‌کالر

GitHub Actions روی pull request به `main` و push به آن، تنظیمات و migrationهای Django را بررسی می‌کند، تست‌های backend را روی PostgreSQL 16 اجرا می‌کند و Nuxt را با Node.js 24 می‌سازد. دیتابیس تست روی runner ساخته می‌شود.

## راه‌اندازی production

این فرایند برای سرور لینوکسی فعلی با Nginx، دو سرویس systemd و یک Git checkout روی `main` طراحی شده است. پیش از اولین اجرا، مسیر checkout و نام هر دو سرویس را از تنظیمات واقعی سرور بردارید. مسیر راه‌اندازی Nuxt در سرویس باید `frontend/.output/server/index.mjs` باشد. اسکریپت Django از `backend/.venv` و `backend/.env` موجود استفاده می‌کند.

### آماده‌سازی سرویس‌های سرور فعلی

فایل‌های [سرویس Django](systemd/novincolor-backend.service) و [سرویس Nuxt](systemd/novincolor-frontend.service) برای checkout فعلی در `/www/wwwroot/novincolor` آماده شده‌اند. Gunicorn روی `127.0.0.1:5000` و Nuxt روی `127.0.0.1:3000` تنظیم شده‌اند. پیش از انتقال، بررسی کنید upstreamهای Nginx با این آدرس‌ها هماهنگ‌اند. مقدار `NUXT_API_BASE` از محیط سرویس خوانده می‌شود و همان پورت `5000` را به Nuxt می‌دهد.

- Gunicorn فعلی از Python مربوط به پنل استفاده می‌کند. برای سرویس جدید، با Python 3.12 در `backend/.venv` یک محیط مجازی اختصاصی بسازید و `backend/requirements-production.txt` را در آن نصب کنید. این فایل نسخهٔ فعلی Gunicorn یعنی `27.0.1` را نصب می‌کند.
- سرویس Django از `backend/gunicorn_conf.py` فعلی استفاده می‌کند. اجرای Gunicorn باید foreground باشد. فایل PID جدید در `/run/novincolor-backend/` ساخته می‌شود و لاگ‌های دسترسی و خطا با `journalctl -u novincolor-backend.service` خوانده می‌شوند. سرویس جدید Gunicorn را با کاربر `www` اجرا می‌کند. دسترسی این کاربر به رسانه‌ها و دیتابیس را پیش از انتقال بررسی کنید.
- سرویس Nuxt از Node نصب‌شدهٔ پنل در `/www/server/nodejs/v24.22.3/bin/node` استفاده می‌کند. برای build روی همین سرور، `DEPLOY_NODE_BIN_DIR` را روی `/www/server/nodejs/v24.22.3/bin` قرار دهید. تنظیمات runtime مثل `NUXT_PUBLIC_SITE_URL` را در صورت نیاز در `/etc/novincolor/nuxt.env` بگذارید.
- دو فایل unit را پیش از انتقال با `systemd-analyze verify` بررسی کنید. پردازه‌های فعلی همین پورت‌ها را در اختیار دارند. شروع سرویس‌های جدید را در یک انتقال برنامه‌ریزی‌شده، بعد از توقف کنترل‌شدهٔ پردازه‌های فعلی و با امکان بازگشت انجام دهید. بعد از شروع موفق سرویس‌ها، نام‌های آن‌ها را در متغیرهای GitHub قرار دهید.
- تغییر سمت سرور در `frontend/nuxt.config.ts` با `NUXT_API_BASE` پوشش داده می‌شود. diff هر دو فایل tracked را قبل از همگام‌سازی ذخیره کنید و تغییرات `frontend/package-lock.json` را جداگانه بررسی کنید. اسکریپت دیپلوی به checkout بدون تغییرات tracked نیاز دارد.

### تنظیم GitHub Actions

- کاربر SSH باید به checkout، پوشه‌های build و فایل‌های موردنیاز Django دسترسی داشته باشد. `git fetch origin main` باید با دسترسی موجود روی سرور و بدون prompt کار کند. برای مخزن خصوصی، دسترسی خواندن Git روی سرور را جداگانه تنظیم کنید.
- اطمینان پیدا کنید `node` و `npm` در نشست غیرتعاملی SSH در دسترس‌اند. از Node.js 24 برای build و اجرای سرویس Nuxt استفاده کنید تا با CI یکسان باشد. سرور برای نصب وابستگی‌ها به رجیستری‌های npm و Python نیاز دارد.
- برای کاربر SSH در sudoers فقط اجرای `/usr/bin/systemctl restart` برای هرکدام از دو سرویس را با نام کامل و `NOPASSWD` مجاز کنید. پیش از اولین اجرا بررسی کنید backup قابل‌بازیابی PostgreSQL در دسترس است.

در تنظیمات مخزن GitHub محیط `production` را بسازید. اگر محدودیت شاخه برای محیط در دسترس است، آن را روی `main` تنظیم کنید. [مستندات محیط‌های GitHub Actions](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

| نوع | نام | مقدار |
| --- | --- | --- |
| Secret | `DEPLOY_SSH_KEY` | کلید خصوصی اختصاصی کاربر دیپلوی، قابل استفاده در اتصال غیرتعاملی |
| Secret | `DEPLOY_KNOWN_HOSTS` | رکورد `known_hosts` با کلید میزبان تأییدشدهٔ سرور. برای پورت غیراستاندارد، نام میزبان به شکل `[host]:port` است. |
| Variable | `DEPLOY_HOST` | نام میزبان یا IPv4 سرور SSH |
| Variable | `DEPLOY_USER` | نام کاربر SSH |
| Variable | `DEPLOY_PORT` | پورت SSH، پیش‌فرض `22` |
| Variable | `DEPLOY_NODE_BIN_DIR` | مسیر پوشهٔ Node و npm روی سرور. اگر خالی باشد، از PATH کاربر SSH استفاده می‌شود. |
| Variable | `DEPLOY_PATH` | مسیر مطلق checkout فعال سایت |
| Variable | `DEPLOY_BACKEND_SERVICE` | نام کامل سرویس Django با پسوند `.service` |
| Variable | `DEPLOY_FRONTEND_SERVICE` | نام کامل سرویس Nuxt با پسوند `.service` |
| Variable | `DEPLOY_SITE_URL` | نشانی HTTPS عمومی سایت، شامل دامنهٔ اصلی |

پس از ادغام فایل‌ها در `main`، در **Actions → CI/CD → Run workflow** شاخهٔ `main` را انتخاب کنید. اگر هر دو job موفق باشند، GitHub همان commit را دیپلوی می‌کند. پس از تأیید اولین اجرا، برای دیپلوی خودکار با هر push موفق به `main` متغیر **سطح مخزن** `PRODUCTION_AUTO_DEPLOY` را روی مقدار `true` قرار دهید.

## اجرای دیپلوی و بازیابی

سرور ابتدا فرانت‌اند را در پوشهٔ موقت می‌سازد. سپس checkout را به commit تأییدشده جلو می‌برد، وابستگی‌های Django را نصب می‌کند، اتصال PostgreSQL را بررسی می‌کند و `migrate` و `collectstatic` را اجرا می‌کند. در پایان خروجی Nuxt را جایگزین می‌کند، سرویس‌ها را restart می‌کند و از طریق HTTPS صفحهٔ اصلی، `/api/health/` و مسیر متصل به دیتابیس `/api/provinces/` را با انتظار پاسخ HTTP 200 بررسی می‌کند. دیپلوی درجا است و restart می‌تواند وقفهٔ کوتاهی ایجاد کند. فایل‌های محیط و رسانه در مسیرهای فعلی می‌مانند.

در صورت خطا، مرحلهٔ ناموفق را در لاگ Actions و وضعیت سرویس را در journal سرور بررسی کنید. اگر خطا موقتی بوده و commit هنوز آخرین نسخهٔ `main` است، همان workflow را دوباره اجرا کنید. پس از تغییر کد، نسخهٔ اصلاحی را از `main` دیپلوی کنید. اگر خطا پس از جایگزینی Nuxt رخ دهد، مسیر خروجی قبلی در لاگ ثبت می‌شود. بازیابی کد و دیتابیس پس از migration نیازمند بررسی سازگاری schema با نسخهٔ قبلی و استفاده از backup در صورت نیاز است.
