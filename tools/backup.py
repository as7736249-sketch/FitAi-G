#!/usr/bin/env python3
"""Create a free local JSON backup of FitForge AI SQLite data."""
from pathlib import Path
import sqlite3, json, time
ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / 'data' / 'fitforge.sqlite3'
BACKUPS = ROOT / 'backups'
BACKUPS.mkdir(exist_ok=True)
TABLES = ['users','plans','progress','exercise_videos','foods','meals','workout_logs','measurements','reminders','achievements','weekly_reports']
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
backup = {'app':'FitForge AI','backup_version':1,'created_at':int(time.time()),'tables':{}}
for table in TABLES:
    try:
        backup['tables'][table] = [dict(r) for r in con.execute(f'SELECT * FROM {table}').fetchall()]
    except Exception as e:
        backup['tables'][table] = {'error': str(e)}
con.close()
out = BACKUPS / f'fitforge_backup_{time.strftime("%Y%m%d_%H%M%S")}.json'
out.write_text(json.dumps(backup, indent=2), encoding='utf-8')
print(out)
