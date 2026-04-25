from database.connection import get_connection

_VALID_STATUSES = {"P", "A", "L"}


def mark_attendance(owner_id, subject_id, session_date, status, student_ref_id=None):
    if status not in _VALID_STATUSES:
        raise ValueError(f"Status must be P, A, or L — got '{status}'")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT id FROM attendance
               WHERE owner_id = ? AND subject_id = ? AND session_date = ?""",
            (owner_id, subject_id, session_date),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                "UPDATE attendance SET status = ? WHERE id = ?",
                (status, existing[0]),
            )
        else:
            cur.execute(
                """INSERT INTO attendance (owner_id, subject_id, session_date, status, student_ref_id)
                   VALUES (?, ?, ?, ?, ?)""",
                (owner_id, subject_id, session_date, status, student_ref_id),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_attendance_log(owner_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT session_date, status
               FROM attendance
               WHERE owner_id = ? AND subject_id = ?
               ORDER BY session_date DESC""",
            (owner_id, subject_id),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def get_percentage(owner_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT COUNT(*),
                      SUM(CASE WHEN status = 'P' THEN 1 ELSE 0 END)
               FROM attendance
               WHERE owner_id = ? AND subject_id = ?""",
            (owner_id, subject_id),
        )
        total, present = cur.fetchone()
        if not total:
            return 0.0
        return round((present / total) * 100, 1)
    finally:
        cur.close(); conn.close()


def get_all_percentages(owner_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT s.id AS subject_id,
                      s.name AS subject_name,
                      COUNT(*) AS total_sessions,
                      SUM(CASE WHEN a.status = 'P' THEN 1 ELSE 0 END) AS present_count
               FROM attendance a
               JOIN subjects s ON s.id = a.subject_id
               WHERE a.owner_id = ?
               GROUP BY s.id, s.name
               ORDER BY s.name""",
            (owner_id,),
        )
        rows = []
        for subject_id, subject_name, total, present in cur.fetchall():
            pct = round((present / total) * 100, 1) if total else 0.0
            rows.append({
                "subject_id":     subject_id,
                "subject_name":   subject_name,
                "percentage":     pct,
                "total_sessions": total,
                "present_count":  present,
            })
        return rows
    finally:
        cur.close(); conn.close()


def get_session_summary(owner_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT session_date,
                      SUM(CASE WHEN status = 'P' THEN 1 ELSE 0 END) AS present,
                      SUM(CASE WHEN status = 'A' THEN 1 ELSE 0 END) AS absent,
                      SUM(CASE WHEN status = 'L' THEN 1 ELSE 0 END) AS late,
                      COUNT(*) AS total
               FROM attendance
               WHERE owner_id = ? AND subject_id = ?
               GROUP BY session_date
               ORDER BY session_date DESC""",
            (owner_id, subject_id),
        )
        rows = []
        for session_date, present, absent, late, total in cur.fetchall():
            pct = round((present / total) * 100, 1) if total else 0.0
            rows.append({
                "session_date": session_date,
                "present":      present,
                "absent":       absent,
                "late":         late,
                "total":        total,
                "percentage":   pct,
            })
        return rows
    finally:
        cur.close(); conn.close()


def get_session_detail(owner_id, subject_id, session_date):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT st.name, st.index_no, att.status
               FROM attendance att
               JOIN students st ON st.id = att.student_ref_id
               WHERE att.owner_id = ?
                 AND att.subject_id = ?
                 AND att.session_date = ?
               ORDER BY st.name""",
            (owner_id, subject_id, session_date),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def get_at_risk_students(lecturer_id, subject_id, threshold=75):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT st.name AS student_name,
                      st.index_no,
                      COUNT(a.id) AS total_sessions,
                      SUM(CASE WHEN a.status = 'P' THEN 1 ELSE 0 END) AS present_count
               FROM students st
               LEFT JOIN attendance a
                      ON a.student_ref_id = st.id AND a.subject_id = ?
               WHERE st.lecturer_id = ? AND st.subject_id = ?
               GROUP BY st.id, st.name, st.index_no""",
            (subject_id, lecturer_id, subject_id),
        )
        results = []
        for student_name, index_no, total, present in cur.fetchall():
            pct = round((present / total) * 100, 1) if total else 0.0
            if pct < threshold:
                results.append({
                    "student_name": student_name,
                    "index_no":     index_no or "",
                    "percentage":   pct,
                })
        return results
    finally:
        cur.close(); conn.close()
