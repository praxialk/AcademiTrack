from database.connection import get_connection


def add_subject(user_id, name, code, semester):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """INSERT INTO subjects (user_id, name, code, semester)
               VALUES (?, ?, ?, ?)""",
            (user_id, name, code or None, semester or None),
        )
        new_id = cur.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_subjects(user_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, name, code, semester FROM subjects WHERE user_id = ? ORDER BY name",
            (user_id,),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def delete_subject(subject_id, user_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM subjects WHERE id = ? AND user_id = ?",
            (subject_id, user_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_students_for_subject(subject_id, lecturer_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT id, index_no, name, email
               FROM students
               WHERE subject_id = ? AND lecturer_id = ?
               ORDER BY name""",
            (subject_id, lecturer_id),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def update_subject(subject_id, name, code, semester):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "UPDATE subjects SET name = ?, code = ?, semester = ? WHERE id = ?",
            (name, code or None, semester or None, subject_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()
