import customtkinter as ctk
from tkinter import messagebox
from controllers import subject_ctrl, assignment_ctrl, attendance_ctrl, grade_ctrl
from controllers import student_ctrl
from controllers.csv_handler import export_to_csv


class ReportsView(ctk.CTkFrame):
    def __init__(self, parent, user_id, role):
        super().__init__(parent, fg_color="transparent")
        self.user_id   = user_id
        self.role      = role
        self._subjects = subject_ctrl.get_subjects(user_id)
        self._active   = self._subjects[0] if self._subjects else None
        self._build_ui()

    # ── dispatch ─────────────────────────────────────────────────

    def _build_ui(self):
        ctk.CTkLabel(self, text="Reports & Export",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(
            anchor="w", pady=(0, 16))
        if self.role == "student":
            self._build_student()
        else:
            self._build_lecturer()

    # ═══════════════════════════════════════════════════════════════
    # STUDENT
    # ═══════════════════════════════════════════════════════════════

    def _build_student(self):
        # export card
        card = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        card.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(card, text="Export Data",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 10))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(0, 16))
        ctk.CTkButton(row, text="Export My Assignments", width=190,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._student_export_assignments).pack(side="left", padx=(0, 10))
        ctk.CTkButton(row, text="Export Attendance Log", width=190,
                      fg_color="transparent", border_width=1,
                      command=self._student_export_attendance).pack(side="left")

        # summary
        self._build_student_summary()

    def _student_export_assignments(self):
        data = assignment_ctrl.get_assignments(self.user_id)
        rows = [
            {"title":       a["title"],
             "subject":     a["subject_name"],
             "due_date":    str(a["due_date"]),
             "status":      a["status"]}
            for a in data
        ]
        export_to_csv(rows, "my_assignments")

    def _student_export_attendance(self):
        data = attendance_ctrl.get_all_percentages(self.user_id)
        rows = [
            {"subject":        r["subject_name"],
             "total_sessions": r["total_sessions"],
             "present":        r["present_count"],
             "percentage":     r["percentage"]}
            for r in data
        ]
        export_to_csv(rows, "my_attendance")

    def _build_student_summary(self):
        att_lookup = {
            r["subject_id"]: r
            for r in attendance_ctrl.get_all_percentages(self.user_id)
        }
        frame = ctk.CTkFrame(self, fg_color="white", corner_radius=12)
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="Summary by Subject",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 8))

        hdr = ctk.CTkFrame(frame, fg_color="#e8e8e8", corner_radius=4)
        hdr.pack(fill="x", padx=16, pady=(0, 4))
        for text, w in [("Subject", 200), ("Attendance %", 130),
                        ("Submitted", 100), ("Total", 80)]:
            ctk.CTkLabel(hdr, text=text, width=w, anchor="w",
                         font=ctk.CTkFont(size=11, weight="bold")).pack(
                side="left", padx=8, pady=6)

        scroll = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        if not self._subjects:
            ctk.CTkLabel(scroll, text="No subjects.", text_color="gray").pack(pady=20)
            return

        for i, s in enumerate(self._subjects):
            bg  = "#f9f9f9" if i % 2 == 0 else "#ffffff"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)

            att      = att_lookup.get(s["id"])
            att_str  = f"{att['percentage']}%" if att else "—"
            att_col  = ("#27ae60" if att["percentage"] >= 75 else "#c0392b") if att else "gray"
            all_a    = assignment_ctrl.get_assignments(self.user_id, subject_id=s["id"])
            done_a   = assignment_ctrl.get_assignments(self.user_id, subject_id=s["id"],
                                                       status_filter="submitted")

            for text, w, color in [
                (s["name"],        200, "black"),
                (att_str,          130, att_col),
                (str(len(done_a)), 100, "#27ae60"),
                (str(len(all_a)),   80, "gray"),
            ]:
                ctk.CTkLabel(row, text=text, width=w, anchor="w",
                             font=ctk.CTkFont(size=11),
                             text_color=color).pack(side="left", padx=8, pady=6)

    # ═══════════════════════════════════════════════════════════════
    # LECTURER
    # ═══════════════════════════════════════════════════════════════

    def _build_lecturer(self):
        if not self._subjects:
            ctk.CTkLabel(self, text="No subjects yet.", text_color="gray",
                         font=ctk.CTkFont(size=14)).pack(pady=60)
            return

        # subject selector
        sel = ctk.CTkFrame(self, fg_color="transparent")
        sel.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(sel, text="Subject:").pack(side="left", padx=(0, 8))
        names      = [s["name"] for s in self._subjects]
        self._sub_var = ctk.StringVar(value=names[0])

        self._lec_export_frame  = ctk.CTkFrame(self, fg_color="transparent")
        self._lec_export_frame.pack(fill="x", pady=(0, 12))
        self._lec_summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._lec_summary_frame.pack(fill="both", expand=True)

        def on_select(name=None):
            self._active = next(s for s in self._subjects if s["name"] == self._sub_var.get())
            self._refresh_lecturer()

        ctk.CTkOptionMenu(sel, values=names, variable=self._sub_var,
                          width=240, command=on_select).pack(side="left")
        self._refresh_lecturer()

    def _refresh_lecturer(self):
        for w in self._lec_export_frame.winfo_children():
            w.destroy()
        for w in self._lec_summary_frame.winfo_children():
            w.destroy()
        self._build_lecturer_exports()
        self._build_lecturer_summary()

    def _build_lecturer_exports(self):
        card = ctk.CTkFrame(self._lec_export_frame, fg_color="white", corner_radius=12)
        card.pack(fill="x")
        ctk.CTkLabel(card, text="Export Data",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 10))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(anchor="w", padx=20, pady=(0, 16))
        ctk.CTkButton(row, text="Student Roster", width=150,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._lec_export_roster).pack(side="left", padx=(0, 8))
        ctk.CTkButton(row, text="Attendance Report", width=160,
                      fg_color="transparent", border_width=1,
                      command=self._lec_export_attendance).pack(side="left", padx=(0, 8))
        ctk.CTkButton(row, text="Grade Sheet", width=130,
                      fg_color="transparent", border_width=1,
                      command=self._lec_export_grades).pack(side="left")

    def _lec_export_roster(self):
        if not self._active:
            return
        data = student_ctrl.get_students(self.user_id, self._active["id"])
        export_to_csv(data, f"{self._active['name']}_roster")

    def _lec_export_attendance(self):
        if not self._active:
            return
        # threshold=101 retrieves all students, not just at-risk
        rows_raw = attendance_ctrl.get_at_risk_students(
            self.user_id, self._active["id"], threshold=101
        )
        rows = [
            {"student_name":   r["student_name"],
             "index_no":       r["index_no"],
             "attendance_pct": r["percentage"]}
            for r in rows_raw
        ]
        export_to_csv(rows, f"{self._active['name']}_attendance")

    def _lec_export_grades(self):
        if not self._active:
            return
        assignments = assignment_ctrl.get_assignments(self.user_id,
                                                      subject_id=self._active["id"])
        rows = []
        for a in assignments:
            for g in grade_ctrl.get_grades(a["id"]):
                rows.append({
                    "student_name": g["student_name"],
                    "index_no":     g["index_no"] or "",
                    "assignment":   a["title"],
                    "marks":        g["marks"] if g["marks"] is not None else "",
                    "feedback":     g["feedback"] or "",
                })
        if not rows:
            messagebox.showinfo("No Data", "No grades recorded for this subject yet.")
            return
        export_to_csv(rows, f"{self._active['name']}_grades")

    def _build_lecturer_summary(self):
        if not self._active:
            return
        frame = ctk.CTkFrame(self._lec_summary_frame, fg_color="white", corner_radius=12)
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="Student Summary",
                     font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 8))

        hdr = ctk.CTkFrame(frame, fg_color="#e8e8e8", corner_radius=4)
        hdr.pack(fill="x", padx=16, pady=(0, 4))
        for text, w in [("Student", 210), ("Index", 100),
                        ("Attendance %", 130), ("Avg Grade", 100)]:
            ctk.CTkLabel(hdr, text=text, width=w, anchor="w",
                         font=ctk.CTkFont(size=11, weight="bold")).pack(
                side="left", padx=8, pady=6)

        scroll = ctk.CTkScrollableFrame(frame, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        students = student_ctrl.get_students(self.user_id, self._active["id"])
        if not students:
            ctk.CTkLabel(scroll, text="No students in this subject.",
                         text_color="gray").pack(pady=20)
            return

        # attendance keyed by student name (no id available from get_at_risk_students)
        att_map = {
            d["student_name"]: d["percentage"]
            for d in attendance_ctrl.get_at_risk_students(
                self.user_id, self._active["id"], threshold=101
            )
        }

        for i, s in enumerate(students):
            bg  = "#f9f9f9" if i % 2 == 0 else "#ffffff"
            row = ctk.CTkFrame(scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)

            pct      = att_map.get(s["name"])
            pct_str  = f"{pct}%" if pct is not None else "—"
            pct_col  = ("#27ae60" if pct >= 75 else "#c0392b") if pct is not None else "gray"

            marks    = [g["marks"] for g in grade_ctrl.get_student_grades(s["id"], self.user_id)
                        if g["marks"] is not None]
            avg      = round(sum(marks) / len(marks), 1) if marks else None
            avg_str  = str(avg) if avg is not None else "—"
            avg_col  = ("#27ae60" if avg >= 50 else "#c0392b") if avg is not None else "gray"

            for text, w, color in [
                (s["name"],            210, "black"),
                (s["index_no"] or "—", 100, "gray"),
                (pct_str,              130, pct_col),
                (avg_str,              100, avg_col),
            ]:
                ctk.CTkLabel(row, text=text, width=w, anchor="w",
                             font=ctk.CTkFont(size=11),
                             text_color=color).pack(side="left", padx=8, pady=6)
