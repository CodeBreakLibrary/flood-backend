import sqlite3
from datetime import datetime

DB_NAME = "flood_data.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id TEXT,
            distance REAL,
            temperature REAL,
            humidity REAL,
            timestamp TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sensor_id TEXT UNIQUE,
            image_b64 TEXT,
            timestamp TEXT
        )
    ''')
    conn.commit()
    conn.close()

def insert_reading(sensor_id, distance, temperature, humidity):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        INSERT INTO readings (sensor_id, distance, temperature, humidity, timestamp)
        VALUES (?, ?, ?, ?, ?)
    ''', (sensor_id, distance, temperature, humidity, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_readings(sensor_id=None):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    if sensor_id:
        c.execute('SELECT * FROM readings WHERE sensor_id = ? ORDER BY id DESC LIMIT 100', (sensor_id,))
    else:
        c.execute('SELECT * FROM readings ORDER BY id DESC LIMIT 100')
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": row[0],
            "sensor_id": row[1],
            "distance": row[2],
            "temperature": row[3],
            "humidity": row[4],
            "timestamp": row[5]
        }
        for row in rows
    ]

def get_all_sensors():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT DISTINCT sensor_id FROM readings')
    rows = c.fetchall()
    conn.close()
    return [row[0] for row in rows]

def upsert_image(sensor_id, image_b64):
    """Insert or overwrite the latest image for a sensor (only 1 row per sensor)."""
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''
        INSERT INTO images (sensor_id, image_b64, timestamp)
        VALUES (?, ?, ?)
        ON CONFLICT(sensor_id) DO UPDATE SET
            image_b64 = excluded.image_b64,
            timestamp = excluded.timestamp
    ''', (sensor_id, image_b64, datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_latest_image(sensor_id):
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('SELECT sensor_id, image_b64, timestamp FROM images WHERE sensor_id = ?', (sensor_id,))
    row = c.fetchone()
    conn.close()
    if row:
        return {
            "sensor_id": row[0],
            "image_b64": row[1],
            "timestamp": row[2]
        }
    return None
