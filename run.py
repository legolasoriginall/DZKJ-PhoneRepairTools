#!/usr/bin/env python3
"""DZKJ PhoneRepairTools - entry point.

Initializes the SQLite database, seeds rich engineering data when the DB is
empty, then serves the Flask application on 0.0.0.0:5000.
"""
import os
import sys

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app  # noqa: E402
from app.database import init_db  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402

BANNER = r"""
================================================================================
   ____  ______ _  __    ____  _   _  ____
  |  _ \\|__  /| |/ /   |  _ \\| | | |/ ___|
  | | | | / / | ' /    | |_) | |_| | |
  | |_| |/ /_ | . \\    |  __/|  _  | |___
  |____//____||_|\\_\\   |_|   |_| |_|\\____|
      DZKJ PhoneRepairTools  ::  Mobile Motherboard CAD & Repair Studio
================================================================================
"""


def main():
    app = create_app()
    with app.app_context():
        init_db()
        stats = seed_if_empty()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    print(BANNER)
    print("  Database      :", app.config["DATABASE_PATH"])
    print("  Uploads       :", app.config["UPLOAD_FOLDER"])
    print("  Gateway mode  :", "ZarinPal v4 (live/sandbox)" if app.config["ZARINPAL_MERCHANT_ID"] else "OFFLINE MOCK gateway")
    if stats:
        print("  Seed          :", stats)
    print("  Local URL     : http://127.0.0.1:%d/" % port)
    print("  Network URL   : http://%s:%d/" % (host, port))
    print("  Demo users    : admin / Admin@1234  |  tech_vip / Vip@1234  |  tech_free / Free@1234")
    print("================================================================================\n")
    app.run(host=host, port=port, debug=os.environ.get("FLASK_DEBUG", "0") == "1", threaded=True)


if __name__ == "__main__":
    main()
