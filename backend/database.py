import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "minesoiliq.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Readings table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            ph REAL NOT NULL,
            nitrogen REAL NOT NULL,
            phosphorus REAL NOT NULL,
            potassium REAL NOT NULL,
            moisture REAL NOT NULL,
            temperature REAL NOT NULL,
            ec REAL NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            data_source TEXT NOT NULL,
            weather_temp REAL,
            weather_rain REAL
        )
    """)
    
    # Node Metadata table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS node_meta (
            node_id TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            data_source TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    
    # Lab Results table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lab_results (
            node_id TEXT NOT NULL,
            sample_date TEXT NOT NULL,
            heavy_metal_mg_kg REAL NOT NULL,
            soc_percent REAL NOT NULL,
            risk_override TEXT NOT NULL,
            PRIMARY KEY (node_id, sample_date)
        )
    """)

    # Scores table to store calculated metrics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reading_id INTEGER UNIQUE,
            node_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            mshi REAL NOT NULL,
            msdi REAL NOT NULL,
            contamination_band TEXT NOT NULL,
            decision_text TEXT NOT NULL,
            FOREIGN KEY (reading_id) REFERENCES readings (id)
        )
    """)
    
    conn.commit()
    conn.close()

# Operations
def save_reading(reading_data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO readings (
            node_id, timestamp, ph, nitrogen, phosphorus, potassium, 
            moisture, temperature, ec, lat, lon, data_source, weather_temp, weather_rain
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        reading_data["node_id"], reading_data["timestamp"], reading_data["ph"],
        reading_data["nitrogen"], reading_data["phosphorus"], reading_data["potassium"],
        reading_data["moisture"], reading_data["temperature"], reading_data["ec"],
        reading_data["lat"], reading_data["lon"], reading_data["data_source"],
        reading_data.get("weather_temp"), reading_data.get("weather_rain")
    ))
    reading_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return reading_id

def save_score(score_data):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO scores (
            reading_id, node_id, timestamp, mshi, msdi, contamination_band, decision_text
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        score_data["reading_id"], score_data["node_id"], score_data["timestamp"],
        score_data["mshi"], score_data["msdi"], score_data["contamination_band"],
        score_data["decision_text"]
    ))
    conn.commit()
    conn.close()

def save_node_meta(node_id, label, lat, lon, data_source, created_at):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO node_meta (node_id, label, lat, lon, data_source, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (node_id, label, lat, lon, data_source, created_at))
    conn.commit()
    conn.close()

def save_lab_result(node_id, sample_date, heavy_metal, soc, risk_override):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO lab_results (node_id, sample_date, heavy_metal_mg_kg, soc_percent, risk_override)
        VALUES (?, ?, ?, ?, ?)
    """, (node_id, sample_date, heavy_metal, soc, risk_override))
    conn.commit()
    conn.close()

def get_nodes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT nm.*, s.mshi, s.msdi, s.contamination_band, s.decision_text, r.timestamp as last_reading_time
        FROM node_meta nm
        LEFT JOIN (
            SELECT node_id, MAX(id) as max_id
            FROM readings
            GROUP BY node_id
        ) latest_r ON nm.node_id = latest_r.node_id
        LEFT JOIN readings r ON latest_r.max_id = r.id
        LEFT JOIN scores s ON r.id = s.reading_id
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_readings(node_id, limit=100, offset=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM readings
        WHERE node_id = ?
        ORDER BY timestamp DESC
        LIMIT ? OFFSET ?
    """, (node_id, limit, offset))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_scores_history(node_id, limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, r.ph, r.nitrogen, r.phosphorus, r.potassium, r.moisture, r.temperature, r.ec, r.weather_temp, r.weather_rain
        FROM scores s
        JOIN readings r ON s.reading_id = r.id
        WHERE s.node_id = ?
        ORDER BY s.timestamp ASC
        LIMIT ?
    """, (node_id, limit))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_latest_scores_for_node(node_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.*, r.ph, r.nitrogen, r.phosphorus, r.potassium, r.moisture, r.temperature, r.ec, r.weather_temp, r.weather_rain
        FROM scores s
        JOIN readings r ON s.reading_id = r.id
        WHERE s.node_id = ?
        ORDER BY s.timestamp DESC
        LIMIT 1
    """, (node_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_latest_lab_result(node_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM lab_results
        WHERE node_id = ?
        ORDER BY sample_date DESC
        LIMIT 1
    """, (node_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None
