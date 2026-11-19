# DZKJ PhoneRepairTools

یک استودیوی آفلاین برای تعمیرکاران برد موبایل با Flask و SQLite. This is a self-contained CAD and repair knowledge base with Persian/English UI, device access control, searchable IC donors, bookmarks, notes, admin import/export and an offline payment simulator.

## اجرا / Run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
python run.py
```
Windows: `run.bat` را اجرا کنید. Linux/macOS: `./run.sh`. سپس به `http://127.0.0.1:5000` بروید.

Demo accounts: `admin / Admin@1234`, `tech_vip / Vip@1234`, `tech_free / Free@1234`.

### اجرای آنلاین از گیت‌هاب / Run online from GitHub

GitHub Pages نمی‌تواند Flask را اجرا کند (فقط فایل استاتیک). برای دسترسی تحت وب از خود ریپو، روی **Code → Codespaces → Create codespace on main** بزنید؛ با `.devcontainer/devcontainer.json` وابستگی‌ها نصب می‌شوند و پورت ۵۰۰۰ عمومی باز می‌شود. سپس در ترمینال Codespace:

```bash
python run.py
```

و آدرس `https://<codespace>-5000.app.github.dev` را باز کنید. این آدرس تا وقتی Codespace خاموش نشده فعال است؛ برای دامنه دائمی از بخش بعدی استفاده کنید.

### دامنه دائمی روی Render / Permanent domain on Render

ایمیج Docker همین ریپو با فایل `render.yaml` دیپلوی می‌شود، آدرس دائمی `https://<service-name>.onrender.com` می‌گیرید و SQLite روی یک **دیسک ماندگار** در `/data` می‌ماند (بین ری‌استارت و دیپلوی پاک نمی‌شود).

مراحل اتصال ریپو:

1. ریپو روی GitHub است؛ در Render به حساب GitHub خودتان اجازهٔ دسترسی به این ریپو را بدهید (برای ریپوی خصوصی، هنگام اتصال GitHub App را روی همین ریپو مجاز کنید).
2. در داشبورد Render: **New → Blueprint**، ریپوی `DZKJ-PhoneRepairTools` را انتخاب و شاخهٔ `main` را تأیید کنید. Render فایل `render.yaml` را می‌خواند و سرویس را از `./Dockerfile` می‌سازد؛ نیازی به تنظیم دستی نیست.
3. پلن باید **پولی** باشد: سرویس رایگان اصلاً دیسک نمی‌گیرد و فایل‌سیستمش با هر ری‌استارت پاک می‌شود. ارزان‌ترین پلن سازگار `0.5c-512mb` است (۷ دلار در ماه) و همان در `render.yaml` ست شده است.
4. متغیرها از پیش در `render.yaml` آمده‌اند: `SECRET_KEY` خودکار ساخته می‌شود، `APP_ENV=production`، `DATABASE_PATH=/data/repair_pro.db`، `UPLOAD_FOLDER=/data/uploads`. فقط اگر درگاه زرین‌پال می‌خواهید `ZARINPAL_MERCHANT_ID` را در تب **Environment** وارد کنید و برای درگاه واقعی `ZARINPAL_SANDBOX=false` بگذارید.
5. **Apply / Create Web Service** را بزنید؛ اولین بیلد چند دقیقه طول می‌کشد. وقتی وضعیت `Live` شد آدرس سرویس دائمی است، `/healthz` باید `200` برگرداند و داده‌های seed در اولین اجرا ساخته می‌شوند.
6. دامنهٔ اختصاصی: **Settings → Custom Domains**، دامنه را اضافه کنید و رکورد `CNAME` که Render نشان می‌دهد را در DNS ثبت کنید.

نکته‌های عملیاتی:

- روی دیسک `/data` هم `repair_pro.db` (و `-wal`/`-shm`) و هم `uploads/` قرار می‌گیرد؛ حذف سرویس یا دیسک، داده را پاک می‌کند.
- دیسک به یک نمونه وصل می‌شود؛ سرویس را تک‌نمونه نگه دارید و برای آن autoscale فعال نکنید.
- فضای دیسک ۱ گیگابایت تعیین شده (۰٫۲۵ دلار به‌ازای هر گیگ در ماه)؛ اندازه را بعداً می‌توان زیاد کرد ولی کم کردن ممکن نیست. Render روزانه snapshot می‌گیرد و ۷ روز نگه می‌دارد.
- با دیسک، دیپلوی بدون قطعی وجود ندارد (نسخهٔ قدیمی قبل از بالا آمدن نسخهٔ جدید خاموش می‌شود) و shutdown delay هم قابل تغییر نیست؛ دیسک در مرحلهٔ build در دسترس نیست، پس seed و مهاجرت فقط هنگام اجرا انجام می‌شود.
- پشتیبان‌گیری: از **Admin Studio** خروجی JSON بگیرید، یا در Shell سرویس `sqlite3 /data/repair_pro.db ".backup '/data/backup.db'"` را اجرا کنید.
- همان ایمیج به‌صورت محلی: `docker build -t dzkj . && docker run -p 5000:5000 -e SECRET_KEY=dev-secret -v dzkj-data:/data dzkj`

## امکانات

- داشبورد کاتالوگ Apple/Samsung/Xiaomi، جست‌وجوی مدل، IC و Net، bookmark و تاریخچه.
- Workbench آفلاین با canvas، split/board/schematic mode، pan/zoom/fit/rotate/mirror، mask و inspector.
- APIهای CAD، lookup چندمدلی، note شخصی و repair cases.
- محدودیت VIP روی Galaxy S23 Ultra و ارتقای محلی با Mock Gateway. برای ZarinPal v4 مقدار `ZARINPAL_MERCHANT_ID` و callback را در environment قرار دهید.
- Admin Studio برای export JSON و import فایل‌های `.brd` یا JSON. نمونه در `sample_files/iphone_charging_subboard.brd` است.

## تست

```bash
python -m unittest discover -s tests -v
```
SQLite و فایل‌های آپلود در `instance/` ساخته می‌شوند. هیچ CDN یا سرویس خارجی برای اجرای پیش‌فرض لازم نیست.

## ساختار پروژه / Repository layout

| مسیر | توضیح |
|---|---|
| `app/` | پکیج Flask: `__init__.py` روت‌ها، `config.py` تنظیمات و محافظ `SECRET_KEY`، `database.py` اسکیمای SQLite و FTS، `auth.py` هش رمز و CSRF، `parsers.py` ایمپورت/اکسپورت BoardView، `payment.py` زرین‌پال، `seed.py` داده اولیه، `catalog.py` ایمپورت انبوه کاتالوگ |
| `templates/` | قالب‌های Jinja (`base.html` + داشبورد، ورک‌بنچ، قیمت‌ها، ادمین، ورود) |
| `static/css/style.css` | استایل کل رابط |
| `static/js/` | `cad-engine.js` رندر canvas، `workbench.js` منطق ورک‌بنچ، `i18n.js` و `admin-studio.js` |
| `tests/test_suite.py` | تست‌های `unittest` (دیتابیس، FTS، لاگین، APIها، ایمپورتر) |
| `sample_files/` | فایل نمونه `.brd` برای تست ایمپورت در Admin Studio |
| `instance/` | دیتابیس SQLite و آپلودهای محلی؛ در گیت نیست |
| `Dockerfile` / `render.yaml` | اجرای کانتینری و دیپلوی روی Render |
| `run.py` / `wsgi.py` | اجرای محلی (Flask dev server) / نقطه ورود gunicorn |
| `run.sh` / `run.bat` | لانچر یک‌کلیکی لینوکس‌مک / ویندوز |

## تنظیمات محیطی / .env setup

`app/config.py` فایل `.env` ریشه پروژه را خودکار می‌خواند (متغیرهای واقعی محیط بر آن اولویت دارند):

```bash
cp .env.example .env
python -c "import secrets;print(secrets.token_hex(32))"   # مقدار خروجی را در SECRET_KEY بگذارید
```

- `SECRET_KEY` اجباری است. اگر خالی بماند: در حالت توسعه یک کلید موقت ساخته و `WARNING` لاگ می‌شود (سشن‌ها با ری‌استارت پاک می‌شوند)، و در پروداکشن (وقتی `APP_ENV=production` یا `RENDER`/`PORT` تنظیم شده باشد) برنامه با `RuntimeError` بالا نمی‌آید. هیچ مقدار پیش‌فرض هاردکدشده‌ای وجود ندارد.
- `DATABASE_PATH` و `UPLOAD_FOLDER` مسیر SQLite و آپلودها هستند. آپلودها به تفکیک کاربر در `UPLOAD_FOLDER/<user_id>/` ذخیره می‌شوند و مسیر `/uploads/<file>` فقط با لاگین و تنها برای فایل‌های خود کاربر (یا ادمین) قابل خواندن است.
- `ZARINPAL_MERCHANT_ID` و `ZARINPAL_SANDBOX` درگاه پرداخت را فعال می‌کنند؛ خالی بودن آن همان Mock Gateway آفلاین است.
- `SESSION_COOKIE_SECURE` در پروداکشن خودکار روشن است (کوکی سشن فقط روی HTTPS ارسال می‌شود) و در توسعه خاموش؛ با `true`/`false` قابل بازنویسی است.
- سخت‌سازی ورود: رمز ثبت‌نام حداقل ۸ کاراکتر، حداکثر ۵ تلاش ناموفق در ۱۵ دقیقه برای هر ترکیب کاربر+IP (ذخیره در جدول `login_attempts`)، خروج فقط با `POST` و توکن CSRF، و سشن بعد از ورود موفق از نو ساخته می‌شود.

## افزودن انبوه مدل‌ها / Bulk catalog import

کاتالوگ با یک فایل CSV یا JSON گسترش می‌یابد، بدون نوشتن کد:

```bash
python -m app.catalog catalog.csv --source "vendor-dataset-2026" --license "commercial" --dry-run
python -m app.catalog catalog.csv --source "vendor-dataset-2026" --license "commercial"
```

ستون‌های شناخته‌شده: `brand`, `brand_slug`, `model`, `release_year`, `network_gen`, `soc_chipset`, `code_name`, `board_number`, `access_level` (`free`/`vip`), `board_width_mm`, `board_height_mm`. فقط `model` و یکی از `brand`/`brand_slug` اجباری‌اند.

- `--dry-run` همان کار را انجام می‌دهد و در پایان rollback می‌کند؛ برای پیش‌نمایش پیش از تغییر دادهٔ واقعی.
- اجرای دوباره همان فایل بی‌خطر است: جفت (برند، مدل) موجود شمرده و رد می‌شود.
- منبع و مجوز هر ردیف در `devices.catalog_source` و `devices.catalog_license` نگه داشته می‌شود؛ ردیف‌های seed با `seed`/`project` علامت می‌خورند.
- این مسیر فقط **متادیتای کاتالوگ** را وارد می‌کند. فایل‌های برد و شماتیک (BoardView/BV/BRD) دارایی سازنده‌ها هستند و از طریق Admin Studio به‌صورت تک‌دستگاهی آپلود می‌شوند، نه در ریپو توزیع نمی‌شوند.
- ریپو خصوصی است؛ دادهٔ خریداری‌شده را فقط در همین ریپوی خصوصی نگه دارید و از انتشار مجدد آن مطابق مجوز خرید مطمئن شوید.
