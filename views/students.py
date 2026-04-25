import customtkinter as ctk
from controllers import student_ctrl, grade_ctrl
from controllers.csv_handler import import_csv, show_import_result, download_template

_ROW_COLORS = ("#f9f9f9", "#ffffff")   # alternating row backgrounds


class StudentsView(ctk.CTkFrame):
    def __init__(self, parent, lecturer_id, subject_id, subject_name):
        super().__init__(parent, fg_color="transparent")
        self.lecturer_id  = lecturer_id
        self.subject_id   = subject_id
        self.subject_name = subject_name
        self._build_ui()
        self.refresh()

    # ── layout ──────────────────────────────────────────────────

    def _build_ui(self):
        # top bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(
            top,
            text=f"{self.subject_name} — Student Roster",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(side="left")
        for text, cmd in [
            ("Export List",        self._export),
            ("Template",           self._download_template),
            ("Import CSV",         self._import_csv),
            ("+ Add Student",      self._open_add),
        ]:
            ctk.CTkButton(top, text=text, width=110,
                          fg_color="transparent" if text != "+ Add Student" else "#2980b9",
                          hover_color="#1a6fa0" if text == "+ Add Student" else None,
                          border_width=0 if text == "+ Add Student" else 1,
                          command=cmd).pack(side="right", padx=3)

        # student count badge
        self.count_label = ctk.CTkLabel(self, text="", text_color="gray",
                                         font=ctk.CTkFont(size=12))
        self.count_label.pack(anchor="w", pady=(0, 6))

        # column headers
        header = ctk.CTkFrame(self, fg_color="#e8e8e8", corner_radius=6)
        header.pack(fill="x", pady=(0, 2))
        for text, w in [("Index No.", 110), ("Name", 200), ("Email", 220)]:
            ctk.CTkLabel(header, text=text, width=w, anchor="w",
                         font=ctk.CTkFont(size=12, weight="bold")).pack(
                side="left", padx=8, pady=6)
        ctk.CTkLabel(header, text="Actions", anchor="e",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(
            side="right", padx=12, pady=6)

        # scrollable student list
        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True)

    # ── data ────────────────────────────────────────────────────

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()
        students = student_ctrl.get_students(self.lecturer_id, self.subject_id)
        count = len(students)
        self.count_label.configure(
            text=f"{count} student{'s' if count != 1 else ''}"
        )
        for i, s in enumerate(students):
            self._add_row(s, bg=_ROW_COLORS[i % 2])

    def _add_row(self, s, bg):
        row = ctk.CTkFrame(self.scroll, fg_color=bg, corner_radius=4)
        row.pack(fill="x", pady=1)

        ctk.CTkLabel(row, text=s["index_no"] or "—", width=110,
                     anchor="w", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=8, pady=7)
        ctk.CTkLabel(row, text=s["name"], width=200,
                     anchor="w", font=ctk.CTkFont(size=12)).pack(
            side="left", padx=4)
        ctk.CTkLabel(row, text=s["email"] or "—", width=220,
                     anchor="w", font=ctk.CTkFont(size=12),
                     text_color="gray").pack(side="left", padx=4)

        ctk.CTkButton(row, text="Delete", width=65,
                      fg_color="#c0392b", hover_color="#a93226",
                      font=ctk.CTkFont(size=11),
                      command=lambda sid=s["id"]: self._delete(sid)).pack(
            side="right", padx=(0, 8), pady=5)
        ctk.CTkButton(row, text="Edit", width=55,
                      fg_color="transparent", border_width=1,
                      font=ctk.CTkFont(size=11),
                      command=lambda rec=s: self._open_edit(rec)).pack(
            side="right", padx=4, pady=5)
        ctk.CTkButton(row, text="Grades", width=65,
                      fg_color="transparent", border_width=1,
                      font=ctk.CTkFont(size=11),
                      command=lambda rec=s: self._open_grades(rec)).pack(
            side="right", padx=4, pady=5)

    # ── actions ─────────────────────────────────────────────────

    def _delete(self, student_id):
        from tkinter import messagebox
        if messagebox.askyesno("Confirm", "Remove this student and all their data?"):
            student_ctrl.delete_student(student_id, self.lecturer_id)
            self.refresh()

    def _open_add(self):
        _StudentFormPopup(self, self.lecturer_id, self.subject_id,
                          on_save=self.refresh)

    def _open_edit(self, record):
        _StudentFormPopup(self, self.lecturer_id, self.subject_id,
                          on_save=self.refresh, record=record)

    def _open_grades(self, record):
        GradesPopup(self, record["id"], record["name"], self.lecturer_id)

    def _download_template(self):
        download_template(
            ["name", "student_index", "email"],
            "students_template.csv",
        )

    def _import_csv(self):
        def row_processor(row):
            student_ctrl.add_student(
                self.lecturer_id, self.subject_id,
                row["name"].strip(),
                row.get("student_index", "").strip(),
                row.get("email", "").strip(),
            )

        success, errors = import_csv(["name", "student_index"], row_processor)
        show_import_result(self, success, errors)
        self.refresh()

    def _export(self):
        from controllers.csv_handler import export_to_csv
        students = student_ctrl.get_students(self.lecturer_id, self.subject_id)
        export_to_csv(students, f"{self.subject_name}_students")


# ── grades popup ─────────────────────────────────────────────────

class GradesPopup(ctk.CTkToplevel):
    def __init__(self, parent, student_id, student_name, lecturer_id):
        super().__init__(parent)
        self.title(f"Grades — {student_name}")
        self.geometry("540x420")
        self.grab_set()
        self._build(student_id, lecturer_id)

    def _build(self, student_id, lecturer_id):
        ctk.CTkLabel(self, text="Assignment Grades",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 8))

        scroll = ctk.CTkScrollableFrame(self, height=300)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        grades = grade_ctrl.get_student_grades(student_id, lecturer_id)
        if not grades:
            ctk.CTkLabel(scroll, text="No grades recorded yet.",
                         text_color="gray").pack(pady=16)
        else:
            for g in grades:
                row = ctk.CTkFrame(scroll, fg_color="transparent")
                row.pack(fill="x", pady=3)
                ctk.CTkLabel(row, text=g["assignment_title"],
                             width=220, anchor="w",
                             font=ctk.CTkFont(size=12)).pack(side="left", padx=4)
                marks_color = "#27ae60" if (g["marks"] or 0) >= 50 else "#c0392b"
                ctk.CTkLabel(row,
                             text=f"{g['marks'] or '—'}",
                             text_color=marks_color,
                             font=ctk.CTkFont(size=14, weight="bold"),
                             width=60).pack(side="left", padx=8)
                ctk.CTkLabel(row, text=g["feedback"] or "",
                             text_color="gray", anchor="w",
                             font=ctk.CTkFont(size=11)).pack(
                    side="left", fill="x", expand=True)

        ctk.CTkButton(self, text="Close", width=120,
                      command=self.destroy).pack(pady=(4, 16))


# ── add / edit popup ─────────────────────────────────────────────

class _StudentFormPopup(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id, subject_id, on_save, record=None):
        super().__init__(parent)
        self.lecturer_id = lecturer_id
        self.subject_id  = subject_id
        self.on_save     = on_save
        self.record      = record
        self.title("Edit Student" if record else "Add Student")
        self.geometry("360x290")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        r = self.record or {}
        p = {"padx": 40, "pady": 5}
        ctk.CTkLabel(self, text="Name").pack(anchor="w", **p)
        self.name_e = ctk.CTkEntry(self, width=280)
        self.name_e.insert(0, r.get("name", ""))
        self.name_e.pack(**p)

        ctk.CTkLabel(self, text="Index No.").pack(anchor="w", **p)
        self.index_e = ctk.CTkEntry(self, width=280)
        self.index_e.insert(0, r.get("index_no") or "")
        self.index_e.pack(**p)

        ctk.CTkLabel(self, text="Email").pack(anchor="w", **p)
        self.email_e = ctk.CTkEntry(self, width=280)
        self.email_e.insert(0, r.get("email") or "")
        self.email_e.pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=2)
        ctk.CTkButton(self, text="Save", width=280,
                      command=self._save).pack(pady=(4, 0))

    def _save(self):
        name  = self.name_e.get().strip()
        index = self.index_e.get().strip()
        email = self.email_e.get().strip()
        if not name:
            self.err.configure(text="Name is required.")
            return
        try:
            if self.record:
                student_ctrl.update_student(
                    self.record["id"], name, index, email
                )
            else:
                student_ctrl.add_student(
                    self.lecturer_id, self.subject_id, name, index, email
                )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))


# ── Toplevel wrapper (used by lecturer dashboard) ────────────────

class StudentsWindow(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id, subject_id=None, subject_name=""):
        super().__init__(parent)
        self.title("Student Roster")
        self.geometry("860x640")
        self.grab_set()
        # If no subject_id given, show a subject picker
        if subject_id is None:
            from controllers.subject_ctrl import get_subjects
            subjects = get_subjects(lecturer_id)
            if not subjects:
                ctk.CTkLabel(self, text="No subjects found.",
                             text_color="gray").pack(pady=40)
                return
            subject_id   = subjects[0]["id"]
            subject_name = subjects[0]["name"]
        view = StudentsView(self, lecturer_id, subject_id, subject_name)
        view.pack(fill="both", expand=True, padx=16, pady=12)
