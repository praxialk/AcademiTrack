import sqlite3
import os
import datetime

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role          TEXT CHECK (role IN ('student','lecturer')),
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS subjects (
    id       INTEGER PRIMARY KEY,
    user_id  INTEGER REFERENCES users(id) ON DELETE CASCADE,
    name     TEXT NOT NULL,
    code     TEXT,
    semester TEXT
);

CREATE TABLE IF NOT EXISTS students (
    id          INTEGER PRIMARY KEY,
    lecturer_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    subject_id  INTEGER REFERENCES subjects(id) ON DELETE CASCADE,
    index_no    TEXT,
    name        TEXT NOT NULL,
    email       TEXT
);

CREATE TABLE IF NOT EXISTS assignments (
    id          INTEGER PRIMARY KEY,
    user_id     INTEGER REFERENCES users(id) ON DELETE CASCADE,
    subject_id  INTEGER REFERENCES subjects(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    description TEXT,
    due_date    DATE NOT NULL,
    status      TEXT DEFAULT 'pending'
                CHECK (status IN ('pending','in_progress','submitted','overdue')),
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS attendance (
    id             INTEGER PRIMARY KEY,
    owner_id       INTEGER REFERENCES users(id) ON DELETE CASCADE,
    student_ref_id INTEGER REFERENCES students(id) ON DELETE CASCADE,
    subject_id     INTEGER REFERENCES subjects(id) ON DELETE CASCADE,
    session_date   DATE NOT NULL,
    status         TEXT CHECK (status IN ('P','A','L'))
);

CREATE TABLE IF NOT EXISTS grades (
    id            INTEGER PRIMARY KEY,
    assignment_id INTEGER REFERENCES assignments(id) ON DELETE CASCADE,
    student_id    INTEGER REFERENCES students(id) ON DELETE CASCADE,
    marks         REAL,
    feedback      TEXT,
    graded_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_assignments_due  ON assignments(due_date);
CREATE INDEX IF NOT EXISTS idx_assignments_user ON assignments(user_id);
CREATE INDEX IF NOT EXISTS idx_attendance_owner ON attendance(owner_id);
"""


sqlite3.register_adapter(datetime.date, lambda d: d.isoformat())
sqlite3.register_adapter(datetime.datetime, lambda dt: dt.isoformat())
sqlite3.register_converter("DATE", lambda b: datetime.date.fromisoformat(b.decode()))
sqlite3.register_converter("TIMESTAMP", lambda b: datetime.datetime.fromisoformat(b.decode()))


def _db_path():
    data_dir = os.path.join(os.path.expanduser("~"), ".academitrack")
    os.makedirs(data_dir, exist_ok=True)
    return os.path.join(data_dir, "academitrack.db")


def get_connection():
    path = _db_path()
    needs_init = not os.path.exists(path)
    conn = sqlite3.connect(path, detect_types=sqlite3.PARSE_DECLTYPES)
    conn.execute("PRAGMA foreign_keys = ON")
    if needs_init:
        conn.executescript(_SCHEMA)
    return conn
