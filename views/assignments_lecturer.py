import customtkinter as ctk
from datetime import datetime
from controllers import assignment_ctrl, grade_ctrl
from controllers.csv_handler import import_csv, show_import_result


def _fmt_date(d):
    try:
        return d.strftime("%-d %b %Y")
    except Exception:
        return str(d)


class AssignmentsLecturerView(ctk.CTkFrame):
    def __init__(self, parent, lecturer_id, subject_id, students_list):
        super().__init__(parent, fg_color="transparent")
        self.lecturer_id  = lecturer_id
        self.subject_id   = subject_id
        self.students     = students_list   # [{id, name, index_no, ...}, ...]
        self._selected    = None            # currently selected assignment dict
        self._grade_rows  = {}             # student_id → {marks_entry, feedback_entry}
        self._build_ui()
        self._load_assignments()

    # ── layout ──────────────────────────────────────────────────

    def _build_ui(self):
        # top bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(top, text="Assignments & Grades",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="Import CSV", width=110,
                      fg_color="transparent", border_width=1,
                      command=self._import_csv).pack(side="right", padx=4)
        ctk.CTkButton(top, text="+ Create Assignment", width=160,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._open_create).pack(side="right", padx=4)

        # two-panel body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # ── left: assignment list (30%) ──────────────────────────
        left = ctk.CTkFrame(body, width=260)
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)

        ctk.CTkLabel(left, text="Assignments",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=10, pady=(10, 6))

        self.list_scroll = ctk.CTkScrollableFrame(left)
        self.list_scroll.pack(fill="both", expand=True, padx=6, pady=(0, 8))

        # ── right: grading panel (70%) ───────────────────────────
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True)

        self.panel_header = ctk.CTkLabel(
            right, text="Select an assignment to grade",
            font=ctk.CTkFont(size=14), text_color="gray",
        )
        self.panel_header.pack(anchor="w", padx=8, pady=(10, 6))

        self.grade_scroll = ctk.CTkScrollableFrame(right)
        self.grade_scroll.pack(fill="both", expand=True, padx=8)

        self.avg_label = ctk.CTkLabel(right, text="",
                                       font=ctk.CTkFont(size=12, weight="bold"),
                                       text_color="gray")
        self.avg_label.pack(anchor="e", padx=12, pady=6)

    # ── assignment list ──────────────────────────────────────────

    def _load_assignments(self):
        for w in self.list_scroll.winfo_children():
            w.destroy()
        assignments = assignment_ctrl.get_assignments(
            self.lecturer_id, subject_id=self.subject_id
        )
        if not assignments:
            ctk.CTkLabel(self.list_scroll, text="No assignments yet.",
                         text_color="gray").pack(pady=16)
            return
        for a in assignments:
            self._add_list_item(a)

    def _add_list_item(self, a):
        graded_count = len(grade_ctrl.get_grades(a["id"]))
        total        = len(self.students)
        selected     = self._selected and self._selected["id"] == a["id"]
        bg           = "#d0e8f8" if selected else "#f2f2f2"

        card = ctk.CTkFrame(self.list_scroll, fg_color=bg, corner_radius=6)
        card.pack(fill="x", pady=3, padx=2)

        ctk.CTkLabel(card, text=a["title"],
                     font=ctk.CTkFont(size=12, weight="bold"),
                     anchor="w", wraplength=200).pack(
            anchor="w", padx=8, pady=(6, 0))
        ctk.CTkLabel(card,
                     text=f"Due: {_fmt_date(a['due_date'])}  |  "
                          f"{graded_count}/{total} graded",
                     font=ctk.CTkFont(size=10), text_color="gray",
                     anchor="w").pack(anchor="w", padx=8, pady=(0, 6))

        card.bind("<Button-1>", lambda e, rec=a: self._select_assignment(rec))
        for child in card.winfo_children():
            child.bind("<Button-1>", lambda e, rec=a: self._select_assignment(rec))

    def _select_assignment(self, assignment):
        self._selected = assignment
        self._load_assignments()   # re-render to show highlight
        self._load_grading_panel()

    # ── grading panel ────────────────────────────────────────────

    def _load_grading_panel(self):
        a = self._selected
        if not a:
            return
        self.panel_header.configure(
            text=f"{a['title']}  —  Due: {_fmt_date(a['due_date'])}",
            text_color="black",
        )
        for w in self.grade_scroll.winfo_children():
            w.destroy()
        self._grade_rows = {}

        # pre-load existing grades: {student_id: grade_dict}
        existing = {g["student_id"]: g for g in grade_ctrl.get_grades(a["id"])}

        # column headers
        hdr = ctk.CTkFrame(self.grade_scroll, fg_color="#e8e8e8", corner_radius=4)
        hdr.pack(fill="x", pady=(0, 4))
        for text, w in [("Student", 180), ("Index", 80), ("Marks", 90), ("Feedback", 0)]:
            ctk.CTkLabel(hdr, text=text, width=w or None, anchor="w",
                         font=ctk.CTkFont(size=11, weight="bold")).pack(
                side="left", padx=6, pady=5)

        if not self.students:
            ctk.CTkLabel(self.grade_scroll,
                         text="No students in this subject.", text_color="gray").pack(pady=12)
        else:
            for i, s in enumerate(self.students):
                self._add_grade_row(s, existing.get(s["id"]), i)

        self._refresh_average()

    def _add_grade_row(self, student, grade, row_idx):
        bg  = "#f9f9f9" if row_idx % 2 == 0 else "#ffffff"
        row = ctk.CTkFrame(self.grade_scroll, fg_color=bg, corner_radius=4)
        row.pack(fill="x", pady=2)

        ctk.CTkLabel(row, text=student["name"], width=180,
                     anchor="w", font=ctk.CTkFont(size=11)).pack(side="left", padx=6)
        ctk.CTkLabel(row, text=student["index_no"] or "—", width=80,
                     anchor="w", font=ctk.CTkFont(size=11),
                     text_color="gray").pack(side="left")

        marks_e = ctk.CTkEntry(row, width=80, placeholder_text="0–100")
        marks_e.pack(side="left", padx=4)
        fb_e = ctk.CTkEntry(row, width=200, placeholder_text="optional feedback")
        fb_e.pack(side="left", padx=4)

        if grade:
            if grade["marks"] is not None:
                marks_e.insert(0, str(grade["marks"]))
            if grade["feedback"]:
                fb_e.insert(0, grade["feedback"])

        err_lbl = ctk.CTkLabel(row, text="", text_color="red",
                                font=ctk.CTkFont(size=10))
        err_lbl.pack(side="left")

        ctk.CTkButton(
            row, text="Save", width=55,
            font=ctk.CTkFont(size=11),
            command=lambda s=student, me=marks_e, fe=fb_e, el=err_lbl: self._save_grade(
                s["id"], me, fe, el
            ),
        ).pack(side="left", padx=4, pady=4)

        self._grade_rows[student["id"]] = (marks_e, fb_e)

    def _save_grade(self, student_id, marks_entry, fb_entry, err_label):
        marks_str = marks_entry.get().strip()
        if not marks_str:
            err_label.configure(text="required")
            return
        try:
            marks = float(marks_str)
        except ValueError:
            err_label.configure(text="number?")
            return
        try:
            grade_ctrl.save_grade(
                self._selected["id"], student_id, marks, fb_entry.get().strip()
            )
            err_label.configure(text="✓", text_color="#27ae60")
            self._refresh_average()
            self._load_assignments()   # update submission count in list
        except Exception as e:
            err_label.configure(text=str(e))

    def _refresh_average(self):
        if not self._selected:
            return
        avg = grade_ctrl.get_class_average(self._selected["id"])
        self.avg_label.configure(
            text=f"Class average: {avg}",
            text_color="#2980b9",
        )

    # ── create assignment popup ──────────────────────────────────

    def _open_create(self):
        _CreateAssignmentPopup(self, self.lecturer_id, self.subject_id,
                               on_save=self._load_assignments)

    # ── CSV import ───────────────────────────────────────────────

    def _import_csv(self):
        lecturer_id = self.lecturer_id
        subject_id  = self.subject_id

        def row_processor(row):
            try:
                due_date = datetime.strptime(
                    row["due_date"].strip(), "%Y-%m-%d"
                ).date()
            except ValueError:
                raise ValueError(f"due_date '{row['due_date']}' must be YYYY-MM-DD")
            assignment_ctrl.add_assignment(
                lecturer_id, subject_id,
                row["title"].strip(),
                row.get("description", "").strip(),
                due_date,
            )

        success, errors = import_csv(["title", "due_date"], row_processor)
        show_import_result(self, success, errors)
        self._load_assignments()


# ── create assignment popup ──────────────────────────────────────

class _CreateAssignmentPopup(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id, subject_id, on_save):
        super().__init__(parent)
        self.lecturer_id = lecturer_id
        self.subject_id  = subject_id
        self.on_save     = on_save
        self.title("Create Assignment")
        self.geometry("380x340")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        p = {"padx": 40, "pady": 5}
        ctk.CTkLabel(self, text="Title").pack(anchor="w", **p)
        self.title_e = ctk.CTkEntry(self, width=300)
        self.title_e.pack(**p)

        ctk.CTkLabel(self, text="Description").pack(anchor="w", **p)
        self.desc_box = ctk.CTkTextbox(self, width=300, height=70)
        self.desc_box.pack(**p)

        ctk.CTkLabel(self, text="Due Date (YYYY-MM-DD)").pack(anchor="w", **p)
        self.due_e = ctk.CTkEntry(self, width=300, placeholder_text="2025-12-31")
        self.due_e.pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=2)
        ctk.CTkButton(self, text="Create", width=300,
                      command=self._save).pack(pady=(4, 0))

    def _save(self):
        title = self.title_e.get().strip()
        due   = self.due_e.get().strip()
        if not title:
            self.err.configure(text="Title is required.")
            return
        try:
            datetime.strptime(due, "%Y-%m-%d")
        except ValueError:
            self.err.configure(text="Due date must be YYYY-MM-DD.")
            return
        try:
            assignment_ctrl.add_assignment(
                self.lecturer_id, self.subject_id, title,
                self.desc_box.get("1.0", "end").strip(), due,
            )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))


# ── Toplevel wrapper ─────────────────────────────────────────────

class AssignmentsLecturerWindow(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id):
        super().__init__(parent)
        self.title("Assignments & Grades")
        self.geometry("1100x700")
        self.grab_set()
        self._lecturer_id = lecturer_id
        self._build_selector()

    def _build_selector(self):
        from controllers.subject_ctrl import get_subjects, get_students_for_subject
        subjects = get_subjects(self._lecturer_id)
        if not subjects:
            ctk.CTkLabel(self, text="No subjects found.",
                         text_color="gray").pack(pady=40)
            return

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(bar, text="Subject:").pack(side="left", padx=(0, 6))
        names   = [s["name"] for s in subjects]
        sub_var = ctk.StringVar(value=names[0])

        self._view_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._view_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        def load(name=None):
            subj    = next(s for s in subjects if s["name"] == sub_var.get())
            students = get_students_for_subject(subj["id"], self._lecturer_id)
            for w in self._view_frame.winfo_children():
                w.destroy()
            AssignmentsLecturerView(
                self._view_frame, self._lecturer_id, subj["id"], students
            ).pack(fill="both", expand=True)

        ctk.CTkOptionMenu(bar, values=names, variable=sub_var,
                          width=220, command=load).pack(side="left")
        load()
