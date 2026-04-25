import bcrypt
import sqlite3
from database.connection import get_connection


def register_user(name, email, password, role):
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name, email, hashed.decode(), role),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        conn.rollback()
        raise ValueError("Email already registered")
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def login_user(email, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, name, role, password_hash FROM users WHERE email = ?",
            (email,),
        )
        user = cur.fetchone()
    finally:
        cur.close(); conn.close()
    if user and bcrypt.checkpw(password.encode(), user[3].encode()):
        return {"id": user[0], "name": user[1], "role": user[2]}
    return None


def change_password(user_id, old_password, new_password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT password_hash FROM users WHERE id = ?",
            (user_id,),
        )
        row = cur.fetchone()
        if not row or not bcrypt.checkpw(old_password.encode(), row[0].encode()):
            raise ValueError("Current password is incorrect")
        new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt())
        cur.execute(
            "UPDATE users SET password_hash = ? WHERE id = ?",
            (new_hash.decode(), user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def update_profile(user_id, name):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE users SET name = ? WHERE id = ?",
            (name, user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()
