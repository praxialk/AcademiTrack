from database.connection import get_connection


def save_grade(assignment_id, student_id, marks, feedback=""):
    if not (0 <= float(marks) <= 100):
        raise ValueError(f"Marks must be between 0 and 100 — got {marks}")
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id FROM grades WHERE assignment_id = ? AND student_id = ?",
            (assignment_id, student_id),
        )
        existing = cur.fetchone()
        if existing:
            cur.execute(
                """UPDATE grades SET marks = ?, feedback = ?, graded_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (marks, feedback or None, existing[0]),
            )
        else:
            cur.execute(
                """INSERT INTO grades (assignment_id, student_id, marks, feedback)
                   VALUES (?, ?, ?, ?)""",
                (assignment_id, student_id, marks, feedback or None),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_grades(assignment_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT g.student_id, st.name AS student_name, st.index_no,
                      g.marks, g.feedback, g.graded_at
               FROM grades g
               JOIN students st ON st.id = g.student_id
               WHERE g.assignment_id = ?
               ORDER BY st.name""",
            (assignment_id,),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def get_student_grades(student_id, lecturer_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT a.title AS assignment_title,
                      s.name AS subject_name,
                      g.marks,
                      g.feedback,
                      a.due_date
               FROM grades g
               JOIN assignments a ON a.id = g.assignment_id
               JOIN subjects s    ON s.id = a.subject_id
               WHERE g.student_id = ? AND a.user_id = ?
               ORDER BY a.due_date DESC""",
            (student_id, lecturer_id),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def get_class_average(assignment_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT AVG(marks) FROM grades WHERE assignment_id = ?",
            (assignment_id,),
        )
        result = cur.fetchone()[0]
        return round(float(result), 1) if result is not None else 0.0
    finally:
        cur.close(); conn.close()


def get_grade_summary(lecturer_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT AVG(g.marks), MAX(g.marks), MIN(g.marks), COUNT(g.id)
               FROM grades g
               JOIN assignments a ON a.id = g.assignment_id
               WHERE a.subject_id = ? AND a.user_id = ?""",
            (subject_id, lecturer_id),
        )
        avg, high, low, graded = cur.fetchone()

        cur.execute(
            """SELECT
                 (SELECT COUNT(*) FROM assignments WHERE subject_id = ? AND user_id = ?) *
                 (SELECT COUNT(*) FROM students WHERE subject_id = ? AND lecturer_id = ?)""",
            (subject_id, lecturer_id, subject_id, lecturer_id),
        )
        total_possible = cur.fetchone()[0] or 0
        graded = graded or 0

        return {
            "avg_grade":      round(float(avg),  1) if avg  else 0.0,
            "highest":        round(float(high), 1) if high else 0.0,
            "lowest":         round(float(low),  1) if low  else 0.0,
            "graded_count":   graded,
            "ungraded_count": max(total_possible - graded, 0),
        }
    finally:
        cur.close(); conn.close()
