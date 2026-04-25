from datetime import date, timedelta
from database.connection import get_connection

_VALID_STATUSES = {"pending", "in_progress", "submitted", "overdue"}


def add_assignment(user_id, subject_id, title, description, due_date):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO assignments (user_id, subject_id, title, description, due_date)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, subject_id, title, description, due_date),
        )
        new_id = cur.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_assignments(user_id, subject_id=None, status_filter=None):
    conn = get_connection()
    cur = conn.cursor()
    try:
        query = """
            SELECT a.id, a.title, a.description, a.due_date, a.status,
                   s.name AS subject_name, s.id AS subject_id
            FROM assignments a
            LEFT JOIN subjects s ON s.id = a.subject_id
            WHERE a.user_id = ?
        """
        params = [user_id]
        if subject_id is not None:
            query += " AND a.subject_id = ?"
            params.append(subject_id)
        if status_filter is not None:
            query += " AND a.status = ?"
            params.append(status_filter)
        query += " ORDER BY a.due_date"
        cur.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def update_status(assignment_id, new_status):
    if new_status not in _VALID_STATUSES:
        raise ValueError(f"Invalid status '{new_status}'. Must be one of: {', '.join(_VALID_STATUSES)}")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE assignments SET status = ? WHERE id = ?",
            (new_status, assignment_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def update_assignment(assignment_id, user_id, title, description, due_date, status):
    if status not in _VALID_STATUSES:
        raise ValueError(f"Invalid status '{status}'.")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """UPDATE assignments
               SET title = ?, description = ?, due_date = ?, status = ?
               WHERE id = ? AND user_id = ?""",
            (title, description, due_date, status, assignment_id, user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def delete_assignment(assignment_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM assignments WHERE id = ? AND user_id = ?",
            (assignment_id, user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_upcoming(user_id, days=3):
    conn = get_connection()
    cur = conn.cursor()
    today = date.today()
    deadline = today + timedelta(days=days)
    try:
        cur.execute(
            """SELECT a.title, s.name AS subject_name, a.due_date
               FROM assignments a
               LEFT JOIN subjects s ON s.id = a.subject_id
               WHERE a.user_id = ?
                 AND a.due_date BETWEEN ? AND ?
                 AND a.status != 'submitted'
               ORDER BY a.due_date""",
            (user_id, today, deadline),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def auto_mark_overdue(user_id):
    conn = get_connection()
    cur = conn.cursor()
    today = date.today()
    try:
        cur.execute(
            """UPDATE assignments
               SET status = 'overdue'
               WHERE user_id = ?
                 AND due_date < ?
                 AND status NOT IN ('submitted', 'overdue')""",
            (user_id, today),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def check_deadlines(user_id):
    conn = get_connection()
    cur = conn.cursor()
    today = date.today()
    soon = today + timedelta(days=3)
    try:
        cur.execute(
            """SELECT a.title, s.name, a.due_date
               FROM assignments a
               JOIN subjects s ON a.subject_id = s.id
               WHERE a.user_id = ?
                 AND a.due_date BETWEEN ? AND ?
                 AND a.status != 'submitted'
               ORDER BY a.due_date""",
            (user_id, today, soon),
        )
        return cur.fetchall()
    finally:
        cur.close(); conn.close()


def get_overdue(user_id):
    conn = get_connection()
    cur = conn.cursor()
    today = date.today()
    try:
        cur.execute(
            """SELECT a.id, a.title, a.description, a.due_date, a.status,
                      s.name AS subject_name
               FROM assignments a
               LEFT JOIN subjects s ON s.id = a.subject_id
               WHERE a.user_id = ?
                 AND a.due_date < ?
                 AND a.status != 'submitted'
               ORDER BY a.due_date""",
            (user_id, today),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()
