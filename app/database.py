import os
import sqlite3

from flask import current_app, g


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,email TEXT UNIQUE NOT NULL,phone TEXT,password_hash TEXT NOT NULL,role TEXT NOT NULL DEFAULT 'technician' CHECK(role IN ('admin','technician')),plan TEXT NOT NULL DEFAULT 'free' CHECK(plan IN ('free','pro','vip')),sub_expires_at TEXT,preferred_lang TEXT NOT NULL DEFAULT 'fa' CHECK(preferred_lang IN ('fa','en')),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY,code TEXT UNIQUE NOT NULL,name_fa TEXT,name_en TEXT,duration_days INTEGER NOT NULL,price_irr INTEGER NOT NULL,features_fa TEXT,features_en TEXT,is_vip INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),plan_id INTEGER NOT NULL REFERENCES plans(id),amount_irr INTEGER NOT NULL,authority TEXT UNIQUE NOT NULL,ref_id TEXT,status TEXT NOT NULL CHECK(status IN ('pending','paid','failed')),gateway_mode TEXT NOT NULL CHECK(gateway_mode IN ('mock','zarinpal')),created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS brands(id INTEGER PRIMARY KEY,name TEXT NOT NULL,slug TEXT UNIQUE NOT NULL,icon TEXT);
CREATE TABLE IF NOT EXISTS devices(id INTEGER PRIMARY KEY,brand_id INTEGER NOT NULL REFERENCES brands(id),model TEXT NOT NULL,code_name TEXT,board_number TEXT,release_year INTEGER,network_gen TEXT,soc_chipset TEXT,access_level TEXT NOT NULL DEFAULT 'free' CHECK(access_level IN ('free','vip')),description_fa TEXT,description_en TEXT,board_width_mm REAL NOT NULL DEFAULT 68,board_height_mm REAL NOT NULL DEFAULT 110,pdf_schematic_file TEXT,top_image_file TEXT,bottom_image_file TEXT,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,catalog_source TEXT,catalog_license TEXT);
CREATE TABLE IF NOT EXISTS nets(id INTEGER PRIMARY KEY,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,name TEXT NOT NULL,category TEXT NOT NULL CHECK(category IN ('power','ground','nc','data','clock','rf')),nominal_voltage REAL,diode_reading TEXT,resistance_ohm REAL,description_fa TEXT,description_en TEXT,UNIQUE(device_id,name));
CREATE TABLE IF NOT EXISTS components(id INTEGER PRIMARY KEY,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,ref_des TEXT NOT NULL,name TEXT,ic_code TEXT,package_type TEXT NOT NULL DEFAULT 'SMD2' CHECK(package_type IN ('BGA','QFN','SMD2','FPC','SOT','TESTPOINT')),side TEXT NOT NULL DEFAULT 'top' CHECK(side IN ('top','bottom')),x_mm REAL NOT NULL DEFAULT 0,y_mm REAL NOT NULL DEFAULT 0,width_mm REAL NOT NULL DEFAULT 1,height_mm REAL NOT NULL DEFAULT 1,rotation_deg REAL NOT NULL DEFAULT 0,sch_x REAL NOT NULL DEFAULT 0,sch_y REAL NOT NULL DEFAULT 0,sch_w REAL NOT NULL DEFAULT 0,sch_h REAL NOT NULL DEFAULT 0,notes_fa TEXT,notes_en TEXT,UNIQUE(device_id,ref_des));
CREATE TABLE IF NOT EXISTS pads(id INTEGER PRIMARY KEY,component_id INTEGER NOT NULL REFERENCES components(id) ON DELETE CASCADE,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,pin_number TEXT,pin_name TEXT,net_id INTEGER REFERENCES nets(id) ON DELETE SET NULL,rel_x_mm REAL NOT NULL DEFAULT 0,rel_y_mm REAL NOT NULL DEFAULT 0,shape TEXT NOT NULL DEFAULT 'circle' CHECK(shape IN ('circle','rect')),diameter_mm REAL NOT NULL DEFAULT .3,diode_override TEXT,voltage_override REAL);
CREATE TABLE IF NOT EXISTS schematic_wires(id INTEGER PRIMARY KEY,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,net_id INTEGER REFERENCES nets(id) ON DELETE CASCADE,x1 REAL,y1 REAL,x2 REAL,y2 REAL,label TEXT);
CREATE TABLE IF NOT EXISTS repair_cases(id INTEGER PRIMARY KEY,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,category TEXT,title_fa TEXT,title_en TEXT,symptoms_fa TEXT,symptoms_en TEXT,steps_fa TEXT,steps_en TEXT,highlight_nets TEXT,highlight_refs TEXT,jumper_paths_json TEXT);
CREATE TABLE IF NOT EXISTS bookmarks(user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(user_id,device_id));
CREATE TABLE IF NOT EXISTS view_history(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,viewed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS tech_notes(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,device_id INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,ref_des TEXT NOT NULL,note_text TEXT NOT NULL DEFAULT '',updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,UNIQUE(user_id,device_id,ref_des));
CREATE TABLE IF NOT EXISTS login_attempts(id INTEGER PRIMARY KEY,attempt_key TEXT NOT NULL,attempted_at TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_login_attempts_key ON login_attempts(attempt_key,attempted_at);
CREATE INDEX IF NOT EXISTS idx_devices_brand ON devices(brand_id); CREATE INDEX IF NOT EXISTS idx_components_code ON components(ic_code); CREATE INDEX IF NOT EXISTS idx_pads_net ON pads(net_id); CREATE INDEX IF NOT EXISTS idx_history_user ON view_history(user_id);
"""

# The FTS table uses external content so the canonical device row remains in
# `devices`; triggers keep the search index in sync without duplicating data.
DEVICE_FTS_SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS devices_fts USING fts5(
    model,
    code_name,
    board_number,
    network_gen,
    soc_chipset,
    description_fa,
    description_en,
    content='devices',
    content_rowid='id'
);
"""


def _migrate_devices(db):
    """Add device metadata to databases created before these columns existed."""
    columns = {row[1] for row in db.execute('PRAGMA table_info(devices)')}
    for name, sql_type in (
        ('release_year', 'INTEGER'),
        ('network_gen', 'TEXT'),
        ('soc_chipset', 'TEXT'),
        ('catalog_source', 'TEXT'),
        ('catalog_license', 'TEXT'),
    ):
        if name not in columns:
            db.execute(f'ALTER TABLE devices ADD COLUMN {name} {sql_type}')


def _ensure_device_fts(db):
    db.executescript(DEVICE_FTS_SCHEMA)
    db.executescript("""
    CREATE TRIGGER IF NOT EXISTS devices_fts_ai AFTER INSERT ON devices BEGIN
        INSERT INTO devices_fts(rowid, model, code_name, board_number, network_gen,
                                soc_chipset, description_fa, description_en)
        VALUES (new.id, new.model, new.code_name, new.board_number, new.network_gen,
                new.soc_chipset, new.description_fa, new.description_en);
    END;
    CREATE TRIGGER IF NOT EXISTS devices_fts_ad AFTER DELETE ON devices BEGIN
        INSERT INTO devices_fts(devices_fts, rowid, model, code_name, board_number,
                                network_gen, soc_chipset, description_fa, description_en)
        VALUES ('delete', old.id, old.model, old.code_name, old.board_number,
                old.network_gen, old.soc_chipset, old.description_fa, old.description_en);
    END;
    CREATE TRIGGER IF NOT EXISTS devices_fts_au AFTER UPDATE ON devices BEGIN
        INSERT INTO devices_fts(devices_fts, rowid, model, code_name, board_number,
                                network_gen, soc_chipset, description_fa, description_en)
        VALUES ('delete', old.id, old.model, old.code_name, old.board_number,
                old.network_gen, old.soc_chipset, old.description_fa, old.description_en);
        INSERT INTO devices_fts(rowid, model, code_name, board_number, network_gen,
                                soc_chipset, description_fa, description_en)
        VALUES (new.id, new.model, new.code_name, new.board_number, new.network_gen,
                new.soc_chipset, new.description_fa, new.description_en);
    END;
    """)
    # Rebuild also repairs an index created against an already-populated table.
    db.execute("INSERT INTO devices_fts(devices_fts) VALUES ('rebuild')")


def get_db():
    if 'db' not in g:
        p = current_app.config['DATABASE_PATH']
        os.makedirs(os.path.dirname(p), exist_ok=True)
        db = sqlite3.connect(p)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA journal_mode=WAL')
        g.db = db
    return g.db


def close_db(e=None):
    db = g.pop('db', None)
    if db:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    _migrate_devices(db)
    _ensure_device_fts(db)
    db.commit()
