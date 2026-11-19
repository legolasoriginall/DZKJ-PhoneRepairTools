import os
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.config import Config
from app.database import get_db, init_db
from app.seed import seed_if_empty


class TestConfig(Config):
    TEST_ROOT = tempfile.mkdtemp(prefix="dzkj-tests-")
    DATABASE_PATH = os.path.join(TEST_ROOT, "test.db")
    UPLOAD_FOLDER = os.path.join(TEST_ROOT, "uploads")
    SECRET_KEY = "test-secret-key"


class BasicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.app.config["TESTING"] = True
        cls.context = cls.app.app_context()
        cls.context.push()
        init_db()
        seed_if_empty()
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        get_db().close()
        cls.context.pop()
        for suffix in ("", "-shm", "-wal"):
            try:
                os.unlink(TestConfig.DATABASE_PATH + suffix)
            except FileNotFoundError:
                pass

    def setUp(self):
        self.client = self.app.test_client()
        self.db = get_db()

    def login(self, username, password):
        with self.client.session_transaction() as session:
            session["csrf_token"] = "test-csrf-token"
        return self.client.post("/login", data={
            "csrf_token": "test-csrf-token",
            "username": username,
            "password": password,
        }, follow_redirects=True)

    def test_database_and_seed_exist(self):
        self.assertTrue(os.path.exists(TestConfig.DATABASE_PATH))
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM devices").fetchone()[0], 95)
        self.assertGreater(self.db.execute("SELECT COUNT(*) FROM components").fetchone()[0], 100)

    def test_seeded_device_metadata(self):
        device = self.db.execute(
            "SELECT release_year, soc_chipset FROM devices WHERE model=?",
            ("iPhone 14 Pro",),
        ).fetchone()
        self.assertIsNotNone(device)
        self.assertEqual(device["release_year"], 2022)
        self.assertEqual(device["soc_chipset"], "Apple A16 Bionic")

    def test_fts_index_tracks_device_insert_update_and_delete(self):
        self.db.execute(
            "INSERT INTO brands(name,slug) VALUES(?,?)", ("Test Brand", "test-brand")
        )
        brand_id = self.db.execute("SELECT id FROM brands WHERE slug='test-brand'").fetchone()[0]
        cursor = self.db.execute(
            "INSERT INTO devices(brand_id,model,code_name,release_year,soc_chipset) "
            "VALUES(?,?,?,?,?)",
            (brand_id, "FTS Fixture Phone", "fixture-code", 2025, "FixtureChip"),
        )
        device_id = cursor.lastrowid
        self.db.commit()
        self.assertEqual(self.db.execute(
            "SELECT rowid FROM devices_fts WHERE devices_fts MATCH ?", ("FixtureChip",)
        ).fetchone()[0], device_id)

        self.db.execute("UPDATE devices SET soc_chipset='UpdatedFixtureChip' WHERE id=?", (device_id,))
        self.db.commit()
        self.assertIsNone(self.db.execute(
            "SELECT rowid FROM devices_fts WHERE devices_fts MATCH ?", ("FixtureChip",)
        ).fetchone())
        self.assertEqual(self.db.execute(
            "SELECT rowid FROM devices_fts WHERE devices_fts MATCH ?", ("UpdatedFixtureChip",)
        ).fetchone()[0], device_id)

        self.db.execute("DELETE FROM devices WHERE id=?", (device_id,))
        self.db.commit()
        self.assertIsNone(self.db.execute(
            "SELECT rowid FROM devices_fts WHERE devices_fts MATCH ?", ("UpdatedFixtureChip",)
        ).fetchone())

    def test_fts_init_is_repeatable_and_rebuilds_existing_rows(self):
        init_db()
        row = self.db.execute(
            "SELECT id FROM devices WHERE model='iPhone 14 Pro'"
        ).fetchone()
        match = self.db.execute(
            "SELECT rowid FROM devices_fts WHERE devices_fts MATCH ?", ("A16",)
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(match[0], row[0])

    def test_catalog_import_is_dry_runnable_and_idempotent(self):
        from app.catalog import import_rows
        rows = [{'brand': 'Acme', 'brand_slug': 'acme', 'model': 'Review Phone',
                 'release_year': '2024', 'soc_chipset': 'ReviewChip'}]
        dry = import_rows(self.db, rows, 'unit-test', 'CC0', dry_run=True)
        self.assertEqual((dry['brands'], dry['devices']), (1, 1))
        self.assertIsNone(self.db.execute("SELECT 1 FROM devices WHERE model='Review Phone'").fetchone())

        self.assertEqual(import_rows(self.db, rows, 'unit-test', 'CC0')['devices'], 1)
        stored = self.db.execute(
            "SELECT catalog_source,catalog_license,release_year FROM devices WHERE model='Review Phone'"
        ).fetchone()
        self.assertEqual((stored['catalog_source'], stored['catalog_license'], stored['release_year']),
                         ('unit-test', 'CC0', 2024))
        self.assertEqual(import_rows(self.db, rows, 'unit-test', 'CC0')['skipped'], 1)

        self.db.execute("DELETE FROM devices WHERE model='Review Phone'")
        self.db.execute("DELETE FROM brands WHERE slug='acme'")
        self.db.commit()

    def test_login_and_search_api(self):
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.assertEqual(self.login("tech_free", "Free@1234").status_code, 200)
        response = self.client.get("/api/search?q=Galaxy")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["results"])

    def test_ic_lookup_and_notes_api(self):
        self.login("tech_free", "Free@1234")
        matches = self.client.get("/api/ic-lookup?code=TPS61280").json["matches"]
        self.assertGreaterEqual(len(matches), 3)
        with self.client.session_transaction() as session:
            session["csrf_token"] = "test-csrf"
        response = self.client.post("/api/notes", json={
            "device_id": 1, "ref_des": "U3300", "note_text": "check VBUS",
            "csrf_token": "test-csrf"
        })
        self.assertEqual(response.status_code, 200)
        note = self.db.execute(
            "SELECT note_text FROM tech_notes WHERE device_id=1 AND ref_des='U3300'"
        ).fetchone()
        self.assertEqual(note[0], "check VBUS")


if __name__ == "__main__":
    unittest.main()
