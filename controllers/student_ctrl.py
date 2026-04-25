from database.connection import get_connection


def add_student(lecturer_id, subject_id, name, index_no, email=""):
    conn = get_connection()
    cur = conn.cursor()
    try:
        if index_no:
            cur.execute(
                """SELECT id FROM students
                   WHERE subject_id = ? AND index_no = ?""",
                (subject_id, index_no),
            )
            if cur.fetchone():
                raise ValueError(f"Index no '{index_no}' already exists in this subject")
        cur.execute(
            """INSERT INTO students (lecturer_id, subject_id, name, index_no, email)
               VALUES (?, ?, ?, ?, ?)""",
            (lecturer_id, subject_id, name, index_no or None, email or None),
        )
        new_id = cur.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def get_students(lecturer_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT id, name, index_no, email
               FROM students
               WHERE lecturer_id = ? AND subject_id = ?
               ORDER BY name""",
            (lecturer_id, subject_id),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()


def delete_student(student_id, lecturer_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "DELETE FROM students WHERE id = ? AND lecturer_id = ?",
            (student_id, lecturer_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def update_student(student_id, name, index_no, email):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """UPDATE students
               SET name = ?, index_no = ?, email = ?
               WHERE id = ?""",
            (name, index_no or None, email or None, student_id),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close(); conn.close()


def import_students_from_rows(lecturer_id, subject_id, rows):
    success = 0
    errors  = []
    for i, row in enumerate(rows, start=1):
        name  = row.get("name", "").strip()
        index = row.get("student_index", "").strip()
        email = row.get("email", "").strip()
        if not name:
            errors.append(f"Row {i}: name is required")
            continue
        try:
            add_student(lecturer_id, subject_id, name, index, email)
            success += 1
        except Exception as e:
            errors.append(f"Row {i}: {e}")
    return success, errors


def get_student_performance(lecturer_id, subject_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """WITH lecture_assignments AS (
                   SELECT id FROM assignments
                   WHERE subject_id = ? AND user_id = ?
               )
               SELECT
                   st.id,
                   st.name,
                   st.index_no,
                   ROUND(COALESCE(
                       SUM(CASE WHEN att.status = 'P' THEN 1.0 ELSE 0 END) * 100 /
                       NULLIF(COUNT(DISTINCT att.id), 0),
                   0), 1) AS attendance_pct,
                   COUNT(DISTINCT g.assignment_id) AS assignments_submitted,
                   (SELECT COUNT(*) FROM lecture_assignments) AS assignments_total,
                   ROUND(COALESCE(AVG(g.marks), 0), 1) AS avg_grade
               FROM students st
               LEFT JOIN attendance att
                      ON att.student_ref_id = st.id
                     AND att.subject_id = ?
                     AND att.owner_id = ?
               LEFT JOIN grades g
                      ON g.student_id = st.id
                     AND g.assignment_id IN (SELECT id FROM lecture_assignments)
               WHERE st.subject_id = ? AND st.lecturer_id = ?
               GROUP BY st.id, st.name, st.index_no
               ORDER BY st.name""",
            (subject_id, lecturer_id,
             subject_id, lecturer_id,
             subject_id, lecturer_id),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    finally:
        cur.close(); conn.close()
