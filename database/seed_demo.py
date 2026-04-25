"""
Demo data seed script for AcademiTrack viva demo.
Run once: python3 database/seed_demo.py
Safe to run multiple times — skips if demo accounts already exist.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import bcrypt
from datetime import date, timedelta
from database.connection import get_connection

_LECTURER_EMAIL = "lecturer@demo.lk"
_STUDENT_EMAIL  = "student@demo.lk"
_PASSWORD       = "demo123"

_SRI_LANKAN_STUDENTS = [
    ("Kavindu Perera",       "CS2301/001"),
    ("Dilani Jayawardena",   "CS2301/002"),
    ("Nuwan Bandara",        "CS2301/003"),
    ("Chamari Silva",        "CS2301/004"),
    ("Lasith Fernando",      "CS2301/005"),
    ("Amali Wickramasinghe", "CS2301/006"),
    ("Tharaka Rajapaksa",    "CS2301/007"),
    ("Sanduni Kumari",       "CS2301/008"),
]


def _hash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def seed():
    conn = get_connection()
    cur  = conn.cursor()
    try:
        # ── guard: skip if already seeded ──────────────────────────
        cur.execute("SELECT id FROM users WHERE email = ?", (_LECTURER_EMAIL,))
        if cur.fetchone():
            print("Demo data already exists, skipping.")
            return

        pw_hash = _hash(_PASSWORD)

        # ── users ──────────────────────────────────────────────────
        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)",
            ("Dr. Rajapaksa", _LECTURER_EMAIL, pw_hash, "lecturer"),
        )
        lecturer_id = cur.lastrowid

        cur.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?,?,?,?)",
            ("Kavindu Perera", _STUDENT_EMAIL, pw_hash, "student"),
        )
        student_user_id = cur.lastrowid

        # ── subjects (lecturer owns) ────────────────────────────────
        cur.execute(
            "INSERT INTO subjects (user_id, name, code, semester) VALUES (?,?,?,?)",
            (lecturer_id, "Database Systems", "CS2301", "Semester 2 2025"),
        )
        db_sys_id = cur.lastrowid

        cur.execute(
            "INSERT INTO subjects (user_id, name, code, semester) VALUES (?,?,?,?)",
            (lecturer_id, "Web Technologies", "CS2302", "Semester 2 2025"),
        )
        web_tech_id = cur.lastrowid

        # ── subjects (student view — same names, student owns) ──────
        cur.execute(
            "INSERT INTO subjects (user_id, name, code, semester) VALUES (?,?,?,?)",
            (student_user_id, "Database Systems", "CS2301", "Semester 2 2025"),
        )
        cur.execute(
            "INSERT INTO subjects (user_id, name, code, semester) VALUES (?,?,?,?)",
            (student_user_id, "Web Technologies", "CS2302", "Semester 2 2025"),
        )

        # ── students enrolled in lecturer's Database Systems ────────
        student_ids = []
        for name, index_no in _SRI_LANKAN_STUDENTS:
            cur.execute(
                """INSERT INTO students (lecturer_id, subject_id, name, index_no, email)
                   VALUES (?,?,?,?,?)""",
                (lecturer_id, db_sys_id,
                 name, index_no,
                 f"{name.split()[0].lower()}@student.ac.lk"),
            )
            student_ids.append(cur.lastrowid)

        # 4 students also in Web Technologies
        wt_students = [
            ("Ravindu Jayasena",  "CS2302/001"),
            ("Nethmi Perera",     "CS2302/002"),
            ("Dinesh Kumara",     "CS2302/003"),
            ("Ishara Madushanka", "CS2302/004"),
        ]
        wt_student_ids = []
        for name, index_no in wt_students:
            cur.execute(
                """INSERT INTO students (lecturer_id, subject_id, name, index_no, email)
                   VALUES (?,?,?,?,?)""",
                (lecturer_id, web_tech_id,
                 name, index_no,
                 f"{name.split()[0].lower()}@student.ac.lk"),
            )
            wt_student_ids.append(cur.lastrowid)

        # ── assignments ─────────────────────────────────────────────
        today = date.today()

        db_assignments = [
            ("ER Diagram Design",           "Draw an ER diagram for a hospital system.",
             today - timedelta(days=30), "submitted"),
            ("SQL Queries Lab",             "Write complex JOIN queries.",
             today - timedelta(days=20), "submitted"),
            ("Normalisation Assignment",    "Normalise the given schema to 3NF.",
             today - timedelta(days=10), "submitted"),
            ("Indexing and Performance",    "Analyse and optimise slow queries.",
             today + timedelta(days=5),  "pending"),
            ("Final Project Proposal",      "Submit a proposal for the semester project.",
             today + timedelta(days=14), "pending"),
        ]
        db_assign_ids = []
        for title, desc, due, status in db_assignments:
            cur.execute(
                """INSERT INTO assignments (user_id, subject_id, title, description, due_date, status)
                   VALUES (?,?,?,?,?,?)""",
                (lecturer_id, db_sys_id, title, desc, due, status),
            )
            db_assign_ids.append(cur.lastrowid)

        wt_assignments = [
            ("HTML & CSS Portfolio",        "Build a personal portfolio site.",
             today - timedelta(days=25), "submitted"),
            ("JavaScript DOM Lab",          "Implement a dynamic todo list.",
             today - timedelta(days=15), "submitted"),
            ("REST API Integration",        "Fetch and display data from a public API.",
             today - timedelta(days=7),  "in_progress"),
            ("Responsive Design Report",    "Document your responsive design approach.",
             today + timedelta(days=8),  "pending"),
            ("Full-Stack Mini Project",     "Build a simple full-stack web app.",
             today + timedelta(days=21), "pending"),
        ]
        wt_assign_ids = []
        for title, desc, due, status in wt_assignments:
            cur.execute(
                """INSERT INTO assignments (user_id, subject_id, title, description, due_date, status)
                   VALUES (?,?,?,?,?,?)""",
                (lecturer_id, web_tech_id, title, desc, due, status),
            )
            wt_assign_ids.append(cur.lastrowid)

        # ── attendance — past 4 weeks, Mon/Wed/Fri ──────────────────
        _STATUS_PATTERN = [
            (0, 90, 5,  5),
            (1, 85, 10, 5),
            (2, 70, 20, 10),
            (3, 95, 3,  2),
            (4, 60, 30, 10),
            (5, 88, 7,  5),
            (6, 75, 15, 10),
            (7, 92, 5,  3),
        ]

        import random
        random.seed(42)

        sessions = []
        d = today - timedelta(weeks=4)
        while d <= today - timedelta(days=1):
            if d.weekday() in (0, 2, 4):
                sessions.append(d)
            d += timedelta(days=1)

        for session_date in sessions:
            for idx, sid in enumerate(student_ids):
                pw, aw, lw = _STATUS_PATTERN[idx][1], _STATUS_PATTERN[idx][2], _STATUS_PATTERN[idx][3]
                status = random.choices(["P", "A", "L"], weights=[pw, aw, lw])[0]
                cur.execute(
                    """INSERT INTO attendance
                           (owner_id, subject_id, session_date, status, student_ref_id)
                       VALUES (?,?,?,?,?)""",
                    (lecturer_id, db_sys_id, session_date, status, sid),
                )

        # ── grades for the 3 past/submitted DB Systems assignments ──
        db_marks = {
            0: (88, 72, 65),
            1: (75, 80, 70),
            2: (55, 48, 45),
            3: (92, 95, 88),
            4: (40, 35, 38),
            5: (82, 78, 80),
            6: (68, 62, 70),
            7: (90, 88, 92),
        }
        submitted_db = db_assign_ids[:3]
        for a_idx, assign_id in enumerate(submitted_db):
            for s_idx, sid in enumerate(student_ids):
                marks = db_marks[s_idx][a_idx]
                feedback = (
                    "Well done!" if marks >= 80
                    else ("Good effort." if marks >= 60 else "Needs improvement.")
                )
                cur.execute(
                    """INSERT INTO grades (assignment_id, student_id, marks, feedback)
                       VALUES (?,?,?,?)""",
                    (assign_id, sid, marks, feedback),
                )

        # grades for 2 past WT assignments
        wt_marks = {
            0: (85, 78),
            1: (70, 65),
            2: (90, 88),
            3: (55, 60),
        }
        submitted_wt = wt_assign_ids[:2]
        for a_idx, assign_id in enumerate(submitted_wt):
            for s_idx, sid in enumerate(wt_student_ids):
                marks = wt_marks[s_idx][a_idx]
                cur.execute(
                    """INSERT INTO grades (assignment_id, student_id, marks, feedback)
                       VALUES (?,?,?,?)""",
                    (assign_id, sid, marks,
                     "Well done!" if marks >= 75 else "Keep working at it."),
                )

        # ── student user's own assignment entries ───────────────────
        cur.execute(
            "SELECT id FROM subjects WHERE user_id = ? AND name = ?",
            (student_user_id, "Database Systems"),
        )
        stu_db_subj = cur.fetchone()[0]
        cur.execute(
            "SELECT id FROM subjects WHERE user_id = ? AND name = ?",
            (student_user_id, "Web Technologies"),
        )
        stu_wt_subj = cur.fetchone()[0]

        stu_assignments = [
            (stu_db_subj, "ER Diagram Design",     today - timedelta(days=30), "submitted"),
            (stu_db_subj, "SQL Queries Lab",        today - timedelta(days=20), "submitted"),
            (stu_db_subj, "Normalisation",          today - timedelta(days=10), "submitted"),
            (stu_db_subj, "Indexing Assignment",    today + timedelta(days=5),  "pending"),
            (stu_db_subj, "Final Project",          today + timedelta(days=14), "pending"),
            (stu_wt_subj, "HTML & CSS Portfolio",   today - timedelta(days=25), "submitted"),
            (stu_wt_subj, "JavaScript DOM Lab",     today - timedelta(days=15), "submitted"),
            (stu_wt_subj, "REST API Integration",   today - timedelta(days=7),  "in_progress"),
            (stu_wt_subj, "Responsive Design",      today + timedelta(days=8),  "pending"),
            (stu_wt_subj, "Full-Stack Project",     today + timedelta(days=21), "pending"),
        ]
        for subj_id, title, due, status in stu_assignments:
            cur.execute(
                """INSERT INTO assignments (user_id, subject_id, title, description, due_date, status)
                   VALUES (?,?,?,?,?,?)""",
                (student_user_id, subj_id, title, "", due, status),
            )

        # student's own attendance (as owner)
        for session_date in sessions:
            status = random.choices(["P", "A", "L"], weights=[88, 8, 4])[0]
            cur.execute(
                """INSERT INTO attendance (owner_id, subject_id, session_date, status)
                   VALUES (?,?,?,?)""",
                (student_user_id, stu_db_subj, session_date, status),
            )
            status = random.choices(["P", "A", "L"], weights=[82, 12, 6])[0]
            cur.execute(
                """INSERT INTO attendance (owner_id, subject_id, session_date, status)
                   VALUES (?,?,?,?)""",
                (student_user_id, stu_wt_subj, session_date, status),
            )

        conn.commit()
        print("Demo data created!")
        print(f"  Lecturer login: {_LECTURER_EMAIL} / {_PASSWORD}")
        print(f"  Student login:  {_STUDENT_EMAIL} / {_PASSWORD}")

    except Exception as e:
        conn.rollback()
        print(f"Error seeding data: {e}")
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    seed()
