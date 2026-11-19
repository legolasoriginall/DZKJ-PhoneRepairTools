"""Bulk device-catalog import from a licensed CSV or JSON file.

Only catalog metadata (brand, model, board label, SoC, release year, ...) is
imported here. BoardView/schematic files stay a per-device admin upload: this
project does not redistribute vendor board data.
"""
import argparse
import csv
import json


def read_rows(path):
    """Return row dicts from a .json (list of objects) or .csv file."""
    if path.lower().endswith('.json'):
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            raise ValueError('JSON catalog must be a list of objects')
        return data
    with open(path, newline='', encoding='utf-8-sig') as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def _number(value, default):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def import_rows(db, rows, source=None, license=None, dry_run=False):
    """Add brands and devices from `rows`.

    Rows without a model or brand are skipped, and an existing (brand, model)
    pair is never overwritten, so re-running an import is safe. `dry_run`
    performs the same work and rolls it back.
    """
    brands = {row['slug']: row['id'] for row in db.execute('SELECT id,slug FROM brands')}
    stats = {'brands': 0, 'devices': 0, 'skipped': 0}
    try:
        for row in rows:
            model = (row.get('model') or '').strip()
            slug = (row.get('brand_slug') or '').strip() or '-'.join((row.get('brand') or '').strip().lower().split())
            if not model or not slug:
                stats['skipped'] += 1
                continue
            if slug not in brands:
                brands[slug] = db.execute('INSERT INTO brands(name,slug) VALUES(?,?)',
                                          ((row.get('brand') or slug).strip(), slug)).lastrowid
                stats['brands'] += 1
            if db.execute('SELECT 1 FROM devices WHERE brand_id=? AND model=?', (brands[slug], model)).fetchone():
                stats['skipped'] += 1
                continue
            access = row.get('access_level')
            db.execute(
                'INSERT INTO devices(brand_id,model,code_name,board_number,release_year,network_gen,soc_chipset,access_level,board_width_mm,board_height_mm,catalog_source,catalog_license) '
                'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                (brands[slug], model,
                 (row.get('code_name') or '').strip() or None,
                 (row.get('board_number') or '').strip() or None,
                 int(_number(row.get('release_year'), 0)) or None,
                 (row.get('network_gen') or '').strip() or None,
                 (row.get('soc_chipset') or '').strip() or None,
                 access if access in ('free', 'vip') else 'free',
                 _number(row.get('board_width_mm'), 68),
                 _number(row.get('board_height_mm'), 110),
                 source, license))
            stats['devices'] += 1
        if dry_run:
            db.rollback()
        else:
            db.commit()
    except Exception:
        db.rollback()
        raise
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(description='Import device catalog rows from CSV or JSON')
    parser.add_argument('path', help='CSV with a header row, or a JSON list of objects')
    parser.add_argument('--source', help='where the data came from (stored per device)')
    parser.add_argument('--license', help='license the data is used under (stored per device)')
    parser.add_argument('--dry-run', action='store_true', help='report what would change, then roll back')
    args = parser.parse_args(argv)

    from . import create_app
    from .database import get_db, init_db

    app = create_app()
    with app.app_context():
        init_db()
        stats = import_rows(get_db(), read_rows(args.path), args.source, args.license, args.dry_run)
    print(json.dumps(stats, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
