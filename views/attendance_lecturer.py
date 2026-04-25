import customtkinter as ctk
from datetime import date, datetime
from controllers import attendance_ctrl
from controllers.csv_handler import import_csv, show_import_result, download_template, export_to_csv

_VALID_STATUSES = {"P", "A", "L"}
_SEG_TO_CODE   = {"P": "P", "A": "A", "L": "L"}


def _fmt_date(d):
    try:
        return d.strftime("%-d %b %Y")
    except Exception:
        return str(d)


class AttendanceLecturerView(ctk.CTkFrame):
    def __init__(self, parent, lecturer_id, subject_id, students_list):
        super().__init__(parent, fg_color="transparent")
        self.lecturer_id  = lecturer_id
        self.subject_id   = subject_id
        self.students     = students_list   # [{id, name, index_no, email}, ...]
        self._build_ui()
        self._load_history()
        self._load_at_risk()

    # ── layout ──────────────────────────────────────────────────

    def _build_ui(self):
        # top bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(top, text="Attendance",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        for text, cmd in [
            ("Export Report",           self._export),
            ("Template",                self._download_template),
            ("Import CSV",              self._import_csv),
            ("Mark Today's Attendance", self._open_mark_popup),
        ]:
            is_primary = text == "Mark Today's Attendance"
            ctk.CTkButton(top, text=text,
                          width=170 if is_primary else 110,
                          fg_color="#2980b9" if is_primary else "transparent",
                          hover_color="#1a6fa0" if is_primary else None,
                          border_width=0 if is_primary else 1,
                          command=cmd).pack(side="right", padx=3)

        # date filter row
        date_row = ctk.CTkFrame(self, fg_color="transparent")
        date_row.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(date_row, text="Session date:").pack(side="left", padx=(0, 6))
        self.date_entry = ctk.CTkEntry(date_row, width=130,
                                        placeholder_text="YYYY-MM-DD")
        self.date_entry.pack(side="left")
        ctk.CTkButton(date_row, text="Load Date", width=100,
                      command=self._load_session_detail).pack(side="left", padx=8)
        self.date_info = ctk.CTkLabel(date_row, text="", text_color="gray",
                                       font=ctk.CTkFont(size=11))
        self.date_info.pack(side="left", padx=8)

        # two-column body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True)

        # ── history panel (left / main) ──────────────────────────
        left = ctk.CTkFrame(body, fg_color="transparent")
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))

        ctk.CTkLabel(left, text="Session History",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")

        # column headers
        hdr = ctk.CTkFrame(left, fg_color="#e8e8e8", corner_radius=6)
        hdr.pack(fill="x", pady=(4, 2))
        for text, w in [("Date", 110), ("Present", 70), ("Absent", 70), ("Late", 60), ("%", 60)]:
            ctk.CTkLabel(hdr, text=text, width=w, anchor="w",
                         font=ctk.CTkFont(size=11, weight="bold")).pack(
                side="left", padx=6, pady=5)

        self.history_scroll = ctk.CTkScrollableFrame(left, height=300)
        self.history_scroll.pack(fill="both", expand=True)

        # session detail area (shown after "Load Date")
        self.detail_frame = ctk.CTkFrame(left, fg_color="transparent")
        self.detail_frame.pack(fill="x", pady=(8, 0))

        # ── at-risk panel (right) ────────────────────────────────
        right = ctk.CTkFrame(body, width=220)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        self.risk_title = ctk.CTkLabel(
            right, text="At Risk (< 75%)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#c0392b",
        )
        self.risk_title.pack(anchor="w", padx=12, pady=(12, 6))

        self.risk_scroll = ctk.CTkScrollableFrame(right)
        self.risk_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))

    # ── data loading ────────────────────────────────────────────

    def _load_history(self):
        for w in self.history_scroll.winfo_children():
            w.destroy()
        sessions = attendance_ctrl.get_session_summary(
            self.lecturer_id, self.subject_id
        )
        if not sessions:
            ctk.CTkLabel(self.history_scroll, text="No sessions recorded yet.",
                         text_color="gray").pack(pady=16)
            return
        for i, s in enumerate(sessions):
            bg = "#f9f9f9" if i % 2 == 0 else "#ffffff"
            row = ctk.CTkFrame(self.history_scroll, fg_color=bg, corner_radius=4)
            row.pack(fill="x", pady=1)
            for text, w in [
                (_fmt_date(s["session_date"]), 110),
                (str(s["present"]),            70),
                (str(s["absent"]),             70),
                (str(s["late"]),               60),
                (f"{s['percentage']}%",        60),
            ]:
                ctk.CTkLabel(row, text=text, width=w, anchor="w",
                             font=ctk.CTkFont(size=11)).pack(
                    side="left", padx=6, pady=5)
            # clicking a row loads its detail
            sd = s["session_date"]
            row.bind("<Button-1>", lambda e, d=sd: self._show_detail(d))

    def _load_at_risk(self):
        for w in self.risk_scroll.winfo_children():
            w.destroy()
        at_risk = attendance_ctrl.get_at_risk_students(
            self.lecturer_id, self.subject_id
        )
        self.risk_title.configure(
            text=f"At Risk (< 75%)  [{len(at_risk)}]"
        )
        if not at_risk:
            ctk.CTkLabel(self.risk_scroll, text="None", text_color="gray").pack(pady=8)
            return
        for s in at_risk:
            ctk.CTkLabel(
                self.risk_scroll,
                text=f"{s['index_no'] or '—'}  {s['student_name']}  {s['percentage']}%",
                text_color="#c0392b",
                anchor="w",
                font=ctk.CTkFont(size=11),
            ).pack(fill="x", pady=2)

    def _load_session_detail(self):
        raw = self.date_entry.get().strip()
        try:
            session_date = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            self.date_info.configure(text="Use YYYY-MM-DD format", text_color="red")
            return
        self._show_detail(session_date)
        self.date_info.configure(text="", text_color="gray")

    def _show_detail(self, session_date):
        for w in self.detail_frame.winfo_children():
            w.destroy()
        records = attendance_ctrl.get_session_detail(
            self.lecturer_id, self.subject_id, session_date
        )
        ctk.CTkLabel(self.detail_frame,
                     text=f"Session: {_fmt_date(session_date)}",
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        scroll = ctk.CTkScrollableFrame(self.detail_frame, height=140)
        scroll.pack(fill="x")
        _BADGE = {"P": ("#27ae60", "Present"), "A": ("#c0392b", "Absent"),
                  "L": ("#e67e22", "Late")}
        for r in records:
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=f"{r['index_no'] or '—'}  {r['name']}",
                         width=220, anchor="w",
                         font=ctk.CTkFont(size=11)).pack(side="left", padx=4)
            color, label = _BADGE.get(r["status"], ("#888", r["status"]))
            ctk.CTkLabel(row, text=label, fg_color=color, text_color="white",
                         corner_radius=8, width=70,
                         font=ctk.CTkFont(size=10, weight="bold")).pack(
                side="left", padx=4)

    # ── mark attendance popup ────────────────────────────────────

    def _open_mark_popup(self):
        _MarkBulkPopup(self, self.lecturer_id, self.subject_id,
                       self.students, on_save=self._after_mark)

    def _after_mark(self):
        self._load_history()
        self._load_at_risk()

    # ── CSV ─────────────────────────────────────────────────────

    def _download_template(self):
        download_template(
            ["student_index", "student_name", "date", "status"],
            "attendance_template.csv",
        )

    def _import_csv(self):
        index_lookup = {
            (s["index_no"] or "").strip(): s
            for s in self.students if s["index_no"]
        }
        subject_id  = self.subject_id
        lecturer_id = self.lecturer_id

        def row_processor(row):
            status = row["status"].strip().upper()
            if status not in _VALID_STATUSES:
                raise ValueError(f"Status '{row['status']}' must be P, A, or L")
            try:
                session_date = datetime.strptime(
                    row["date"].strip(), "%Y-%m-%d"
                ).date()
            except ValueError:
                raise ValueError(f"Date '{row['date']}' must be YYYY-MM-DD")
            student = index_lookup.get(row["student_index"].strip())
            if student is None:
                raise ValueError(
                    f"Student index '{row['student_index']}' not found"
                )
            attendance_ctrl.mark_attendance(
                lecturer_id, subject_id, session_date, status,
                student_ref_id=student["id"],
            )

        success, errors = import_csv(
            ["student_index", "date", "status"], row_processor
        )
        show_import_result(self, success, errors)
        self._after_mark()

    def _export(self):
        sessions = attendance_ctrl.get_session_summary(
            self.lecturer_id, self.subject_id
        )
        export_to_csv(
            [{**s, "session_date": str(s["session_date"])} for s in sessions],
            "attendance_report",
        )


# ── bulk mark popup ──────────────────────────────────────────────

class _MarkBulkPopup(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id, subject_id, students, on_save):
        super().__init__(parent)
        self.lecturer_id = lecturer_id
        self.subject_id  = subject_id
        self.students    = students
        self.on_save     = on_save
        today            = str(date.today())
        self.title(f"Mark Attendance — {today}")
        self.geometry("480x520")
        self.grab_set()
        self._build(today)

    def _build(self, today):
        ctk.CTkLabel(self, text=f"Date: {today}",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 8))

        self._status_vars = {}
        scroll = ctk.CTkScrollableFrame(self, height=360)
        scroll.pack(fill="both", expand=True, padx=20)

        if not self.students:
            ctk.CTkLabel(scroll, text="No students in this subject.",
                         text_color="gray").pack(pady=20)
        else:
            for s in self.students:
                row = ctk.CTkFrame(scroll, fg_color="transparent")
                row.pack(fill="x", pady=4)
                ctk.CTkLabel(row,
                             text=f"{s['index_no'] or '—'}  {s['name']}",
                             width=200, anchor="w",
                             font=ctk.CTkFont(size=12)).pack(side="left")
                var = ctk.StringVar(value="A")
                ctk.CTkSegmentedButton(
                    row, values=["P", "A", "L"],
                    variable=var, width=160,
                ).pack(side="right")
                self._status_vars[s["id"]] = var

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=4)
        ctk.CTkButton(self, text="Save All", width=200,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=lambda d=today: self._save_all(d)).pack(pady=(4, 16))

    def _save_all(self, session_date):
        errors = []
        for student_id, var in self._status_vars.items():
            try:
                attendance_ctrl.mark_attendance(
                    self.lecturer_id, self.subject_id,
                    session_date, var.get(),
                    student_ref_id=student_id,
                )
            except Exception as e:
                errors.append(str(e))
        if errors:
            self.err.configure(text=f"{len(errors)} error(s) — check console")
            return
        self.on_save()
        self.destroy()


# ── Toplevel wrapper ─────────────────────────────────────────────

class AttendanceLecturerWindow(ctk.CTkToplevel):
    def __init__(self, parent, lecturer_id):
        super().__init__(parent)
        self.title("Attendance")
        self.geometry("1000x680")
        self.grab_set()
        self._lecturer_id = lecturer_id
        self._build_selector()

    def _build_selector(self):
        from controllers.subject_ctrl import get_subjects, get_students_for_subject
        subjects = get_subjects(self._lecturer_id)
        if not subjects:
            ctk.CTkLabel(self, text="No subjects found.", text_color="gray").pack(pady=40)
            return

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=16, pady=8)
        ctk.CTkLabel(bar, text="Subject:").pack(side="left", padx=(0, 6))
        names   = [s["name"] for s in subjects]
        sub_var = ctk.StringVar(value=names[0])

        self._view_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._view_frame.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        def load(name=None):
            subj = next(s for s in subjects if s["name"] == sub_var.get())
            students = get_students_for_subject(subj["id"], self._lecturer_id)
            for w in self._view_frame.winfo_children():
                w.destroy()
            AttendanceLecturerView(
                self._view_frame, self._lecturer_id, subj["id"], students
            ).pack(fill="both", expand=True)

        ctk.CTkOptionMenu(bar, values=names, variable=sub_var,
                          width=220, command=load).pack(side="left")
        load()
