import sqlite3, os, threading
from datetime import datetime
from contextlib import contextmanager

DB_PATH = "agroshield.db"
_lock = threading.Lock()

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                animal_name TEXT,
                confidence REAL,
                threat_level TEXT,
                source TEXT,
                camera_id TEXT DEFAULT 'CAM-UNK',
                alert_status TEXT DEFAULT 'Unresolved',
                tracking_id INTEGER,
                duration_sec REAL DEFAULT 0,
                field_id TEXT DEFAULT 'FLD-UNK',
                field_name TEXT,
                direction TEXT DEFAULT 'Unknown'
            );
            CREATE TABLE IF NOT EXISTS fields (
                field_id TEXT PRIMARY KEY,
                field_name TEXT,
                crop_type TEXT,
                area_size REAL,
                latitude REAL,
                longitude REAL,
                status TEXT DEFAULT 'Active'
            );
            CREATE TABLE IF NOT EXISTS cameras (
                camera_id TEXT PRIMARY KEY,
                camera_name TEXT,
                field_id TEXT,
                latitude REAL,
                longitude REAL,
                status TEXT DEFAULT 'Online'
            );
            CREATE INDEX IF NOT EXISTS idx_threat ON detections(threat_level);
            CREATE INDEX IF NOT EXISTS idx_ts ON detections(timestamp);
        """)
        conn.commit()

_last_detection_time = {}

def _check_cooldown(animal_name, cooldown_sec):
    import time
    now = time.time()
    last = _last_detection_time.get(animal_name, 0)
    if now - last < cooldown_sec:
        return False  # still in cooldown
    _last_detection_time[animal_name] = now
    return True

def add_detection(animal_name, confidence, threat_level, source,
                  camera_id="CAM-UNK", alert_status="Unresolved",
                  check_cooldown=False, cooldown=0,
                  tracking_id=None, duration=0.0,
                  field_name="Unknown", field_id="FLD-UNK", direction="Unknown"):
    if check_cooldown and cooldown > 0:
        if not _check_cooldown(animal_name, cooldown):
            return False
            
    init_db()
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _lock:
        conn = get_conn()
        conn.execute("""
            INSERT INTO detections
            (timestamp,animal_name,confidence,threat_level,source,
             camera_id,alert_status,tracking_id,duration_sec,field_id,field_name,direction)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """, (ts,animal_name,confidence,threat_level,source,
              camera_id,alert_status,tracking_id,duration,field_id,field_name,direction))
        conn.commit()
        conn.close()

def get_all_detections():
    import pandas as pd
    init_db()
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM detections ORDER BY timestamp DESC", conn)
    conn.close()
    return df

def resolve_alert(timestamp):
    init_db()
    conn = get_conn()
    conn.execute("UPDATE detections SET alert_status='Resolved' WHERE timestamp=?", (timestamp,))
    conn.commit()
    conn.close()
    return True

def get_all_fields():
    import pandas as pd
    init_db()
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM fields", conn)
    conn.close()
    return df

def add_field(field_id, field_name, crop_type, area_size, latitude, longitude, status="Active"):
    init_db()
    conn = get_conn()
    conn.execute("""INSERT OR REPLACE INTO fields VALUES (?,?,?,?,?,?,?)""",
                 (field_id,field_name,crop_type,area_size,latitude,longitude,status))
    conn.commit()
    conn.close()

def get_all_cameras():
    import pandas as pd
    init_db()
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM cameras", conn)
    conn.close()
    return df

def add_camera(camera_id, camera_name, field_id, latitude, longitude, status="Online"):
    init_db()
    conn = get_conn()
    conn.execute("""INSERT OR REPLACE INTO cameras VALUES (?,?,?,?,?,?)""",
                 (camera_id,camera_name,field_id,latitude,longitude,status))
    conn.commit()
    conn.close()

def clear_detection_history():
    init_db()
    conn = get_conn()
    conn.execute("DELETE FROM detections")
    conn.commit()
    conn.close()
    return True

def delete_field(field_id):
    init_db()
    conn = get_conn()
    conn.execute("DELETE FROM fields WHERE field_id=?", (field_id,))
    conn.commit()
    conn.close()
    return True

def update_field(field_id, field_name, crop_type, area_size, latitude, longitude):
    init_db()
    conn = get_conn()
    conn.execute("UPDATE fields SET field_name=?, crop_type=?, area_size=?, latitude=?, longitude=? WHERE field_id=?",
                 (field_name, crop_type, area_size, latitude, longitude, field_id))
    conn.commit()
    conn.close()
    return True

def delete_camera(camera_id):
    init_db()
    conn = get_conn()
    conn.execute("DELETE FROM cameras WHERE camera_id=?", (camera_id,))
    conn.commit()
    conn.close()
    return True

def update_camera_status(camera_id, status):
    init_db()
    conn = get_conn()
    conn.execute("UPDATE cameras SET status=? WHERE camera_id=?", (status, camera_id))
    conn.commit()
    conn.close()
    return True
