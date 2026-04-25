import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import date
from database.connection import get_connection
from controllers import attendance_ctrl


def _get_subjects(user_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT id, name FROM subjects WHERE user_id = %s ORDER BY name",
            (user_id,),
        )
        return cur.fetchall()  # list of (id, name)
    finally:
        cur.close(); conn.close()


def _get_students(subject_id, lecturer_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """SELECT id, name FROM students
               WHERE subject_id = %s AND lecturer_id = %s
               ORDER BY name""",
            (subject_id, lecturer_id),
        )
        return cur.fetchall()  # list of (id, name)
    finally:
        cur.close(); conn.close()


class AttendanceWindow(ctk.CTkToplevel):
    def __init__(self, parent, owner_id, role="student"):
        super().__init__(parent)
        self.owner_id = owner_id
        self.role     = role
        self.title("Attendance")
        self.geometry("820x640")
        self.grab_set()
        self._subjects    = _get_subjects(owner_id)
        self._student_map = {}   # name → student db id (lecturer only)
        self._build_ui()
        if self._subjects:
            self._on_subject_change()

    def _build_ui(self):
        # ── header ──────────────────────────────────────────────
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 0))
        ctk.CTkLabel(top, text="Attendance",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(side="left")

        # ── subject selector + percentage ───────────────────────
        sub_row = ctk.CTkFrame(self, fg_color="transparent")
        sub_row.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(sub_row, text="Subject:").pack(side="left", padx=(0, 8))
        names = [n for _, n in self._subjects] or ["(no subjects)"]
        self.subject_var = ctk.StringVar(value=names[0])
        ctk.CTkOptionMenu(
            sub_row, values=names,
            variable=self.subject_var, width=200,
            command=lambda _: self._on_subject_change(),
        ).pack(side="left")
        self.pct_label = ctk.CTkLabel(sub_row, text="")
        self.pct_label.pack(side="left", padx=16)

        # ── mark form ───────────────────────────────────────────
        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=16, pady=(0, 8))

        ctk.CTkLabel(form, text="Date (YYYY-MM-DD):").pack(side="left", padx=(12, 4))
        self.date_entry = ctk.CTkEntry(
            form, width=140, placeholder_text=str(date.today())
        )
        self.date_entry.pack(side="left", padx=4)

        ctk.CTkLabel(form, text="Status:").pack(side="left", padx=(12, 4))
        self.status_var = ctk.StringVar(value="P")
        ctk.CTkOptionMenu(form, values=["P", "A", "L"],
                          variable=self.status_var, width=80).pack(side="left", padx=4)

        if self.role == "lecturer":
            ctk.CTkLabel(form, text="Student:").pack(side="left", padx=(12, 4))
            self.student_var = ctk.StringVar(value="")
            self.student_menu = ctk.CTkOptionMenu(
                form, values=["(no students)"],
                variable=self.student_var, width=180,
            )
            self.student_menu.pack(side="left", padx=4)

        ctk.CTkButton(form, text="Mark", width=90,
                      command=self._mark).pack(side="left", padx=(12, 8))

        # ── table ───────────────────────────────────────────────
        cols = ("Date", "Status")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=20)
        for col in cols:
            self.tree.heading(col, text=col)
        self.tree.column("Date",   width=200)
        self.tree.column("Status", width=120)
        self.tree.pack(fill="both", expand=True, padx=16, pady=6)

    def _current_subject_id(self):
        name = self.subject_var.get()
        return next((sid for sid, n in self._subjects if n == name), None)

    def _on_subject_change(self):
        sid = self._current_subject_id()
        if sid is None:
            return
        if self.role == "lecturer":
            students = _get_students(sid, self.owner_id)
            names = [n for _, n in students] or ["(no students)"]
            self._student_map = {n: student_id for student_id, n in students}
            self.student_menu.configure(values=names)
            self.student_var.set(names[0])
        self._load_table()
        self._update_pct()

    def _load_table(self):
        sid = self._current_subject_id()
        if sid is None:
            return
        self.tree.delete(*self.tree.get_children())
        for r in attendance_ctrl.get_attendance(self.owner_id, sid):
            self.tree.insert("", "end",
                             values=(str(r["session_date"]), r["status"]))

    def _update_pct(self):
        sid = self._current_subject_id()
        if sid is None:
            return
        pct = attendance_ctrl.get_percentage(self.owner_id, sid)
        self.pct_label.configure(text=f"Attendance: {pct:.1f}%")

    def _mark(self):
        sid = self._current_subject_id()
        if sid is None:
            return
        session_date = self.date_entry.get().strip() or str(date.today())
        status       = self.status_var.get()
        student_ref  = None
        if self.role == "lecturer":
            student_ref = self._student_map.get(self.student_var.get())
        try:
            attendance_ctrl.mark_attendance(
                self.owner_id, sid, session_date, status, student_ref
            )
            self._load_table()
            self._update_pct()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)
