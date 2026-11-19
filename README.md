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

و آدرس `https://<codespace>-5000.app.github.dev` را باز کنید. این آدرس تا وقتی Codespace خاموش نشده فعال است؛ برای دامنه دائمی، ایمیج Docker همین ریپو را روی یک هاست کانتینری (Render/Railway/Fly) دیپلوی کنید.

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
