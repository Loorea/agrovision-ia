import sqlite3
from datetime import datetime
from typing import List, Dict, Optional

from services.config import DB_PATH


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS detections (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            event_time  TEXT    NOT NULL,
            label       TEXT    NOT NULL,
            confidence  REAL    NOT NULL,
            image_path  TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def save_event(label: str, confidence: float, image_path: Optional[str] = None) -> None:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO detections (event_time, label, confidence, image_path) VALUES (?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), label, round(confidence, 4), image_path),
    )
    conn.commit()
    conn.close()


def get_recent_events(limit: int = 50) -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, event_time, label, confidence, image_path "
        "FROM detections ORDER BY id DESC LIMIT ?",
        (limit,),
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def count_events() -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM detections")
    count = cursor.fetchone()[0]
    conn.close()
    return count
