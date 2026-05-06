import sqlite3
import shutil
import os
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, 'packs.db')

def get_connection():
    return sqlite3.connect(DB_FILE)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS packs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            jan_code TEXT NOT NULL,
            brand_name TEXT NOT NULL,
            pack_code TEXT NOT NULL UNIQUE,
            registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_setting(key: str, default: str = "") -> str:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else default

def set_setting(key: str, value: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    ''', (key, value))
    conn.commit()
    conn.close()

def add_pack(jan_code: str, brand_name: str, pack_code: str):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            'INSERT INTO packs (jan_code, brand_name, pack_code) VALUES (?, ?, ?)',
            (jan_code, brand_name, pack_code)
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def get_brand_stats(period="all"):
    conn = get_connection()
    cursor = conn.cursor()
    
    query = '''
        SELECT brand_name, COUNT(*) as count 
        FROM packs 
    '''
    
    where_clause = ""
    if period == "today":
        where_clause = "WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime')"
    elif period == "week":
        where_clause = "WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime', '-7 days')"
    elif period == "month":
        where_clause = "WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime', '-30 days')"
        
    query += where_clause + " GROUP BY brand_name ORDER BY count DESC"
    
    cursor.execute(query)
    results = cursor.fetchall()
    conn.close()
    return results

def get_recent_packs(limit=50):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, jan_code, brand_name, pack_code, datetime(registered_at, 'localtime')
        FROM packs 
        ORDER BY id DESC LIMIT ?
    ''', (limit,))
    results = cursor.fetchall()
    conn.close()
    return results

def delete_pack(pack_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM packs WHERE id = ?', (pack_id,))
    conn.commit()
    conn.close()

def backup_db(custom_dir=None):
    if not os.path.exists(DB_FILE):
        return False, "Database not initialized yet."
    
    backup_dir = custom_dir if custom_dir else os.path.join(BASE_DIR, "backups")
    os.makedirs(backup_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_name = os.path.join(backup_dir, f"packs_{timestamp}.db.bak")
    
    try:
        shutil.copy2(DB_FILE, backup_name)
        return True, backup_name
    except Exception as e:
        return False, str(e)

def auto_backup_rotate(backup_dir, max_count):
    """Delete oldest backup files if count exceeds max_count."""
    try:
        files = sorted(
            [f for f in os.listdir(backup_dir) if f.endswith('.db.bak')],
            key=lambda f: os.path.getmtime(os.path.join(backup_dir, f))
        )
        while len(files) > max_count:
            os.remove(os.path.join(backup_dir, files.pop(0)))
    except Exception:
        pass

def get_today_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT count(*) FROM packs 
        WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime')
    ''')
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0

def get_week_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT count(*) FROM packs 
        WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime', '-7 days')
    ''')
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0

def get_month_count() -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT count(*) FROM packs 
        WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime', '-30 days')
    ''')
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0

def get_daily_counts(days=7):
    """
    Returns a dict mapping string dates ('YYYY-MM-DD') to pack counts for the last 'days' days.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f'''
        SELECT date(registered_at, 'localtime') as d, count(*) as c
        FROM packs
        WHERE datetime(registered_at, 'localtime') >= date('now', 'localtime', '-{days-1} days')
        GROUP BY d
        ORDER BY d ASC
    ''')
    results = cursor.fetchall()
    conn.close()
    
    data = {row[0]: row[1] for row in results}
    return data
