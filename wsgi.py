"""WSGI entry point used by gunicorn (Docker) and production deployments."""
import os
import sys

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app  # noqa: E402
from app.database import init_db  # noqa: E402
from app.seed import seed_if_empty  # noqa: E402

app = create_app()
with app.app_context():
    init_db()
    seed_if_empty()
