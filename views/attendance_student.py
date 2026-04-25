import customtkinter as ctk
from datetime import date
from controllers import attendance_ctrl

_STATUS_MAP = {"Present": "P", "Absent": "A", "Late": "L"}
_BADGE_COLOR = {"P": "#27ae60", "A": "#c0392b", "L": "#e67e22"}
_BADGE_LABEL = {"P": "Present", "A": "Absent", "L": "Late"}


def _fmt_log_date(d):
    """date object → 'Mon 14 Apr'"""
    try:
        return d.strftime("%a %-d %b")
    except Exception:
        return str(d)


class AttendanceStudentView(ctk.CTkFrame):
    def __init__(self, parent, user_id, subjects_list):
        super().__init__(parent, fg_color="transparent")
        self.user_id  = user_id
        # subjects_list: [{id, name, ...}, ...]
        self.subjects = subjects_list
        self._build_ui()
        if self.subjects:
            self._on_subject_change(self.subjects[0]["name"])

    # ── layout ──────────────────────────────────────────────────

    def _build_ui(self):
        ctk.CTkLabel(self, text="My Attendance",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(anchor="w", pady=(0, 12))

        # subject selector
        sel_row = ctk.CTkFrame(self, fg_color="transparent")
        sel_row.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(sel_row, text="Subject:").pack(side="left", padx=(0, 8))
        names = [s["name"] for s in self.subjects] or ["(no subjects)"]
        self.subject_var = ctk.StringVar(value=names[0])
        ctk.CTkOptionMenu(sel_row, values=names,
                          variable=self.subject_var, width=220,
                          command=self._on_subject_change).pack(side="left")

        # summary card
        self.summary_card = ctk.CTkFrame(self, height=90, corner_radius=12)
        self.summary_card.pack(fill="x", pady=(0, 6))
        self.summary_card.pack_propagate(False)

        self.pct_label = ctk.CTkLabel(
            self.summary_card, text="— %",
            font=ctk.CTkFont(size=36, weight="bold"),
        )
        self.pct_label.pack(pady=(12, 0))

        self.warning_label = ctk.CTkLabel(
            self, text="", text_color="#c0392b",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.warning_label.pack(pady=(0, 8))

        # mark button
        ctk.CTkButton(self, text="Mark Attendance", width=180,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._open_mark_popup).pack(anchor="w", pady=(0, 12))

        # log
        ctk.CTkLabel(self, text="Attendance Log",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w", pady=(0, 4))
        self.log_frame = ctk.CTkScrollableFrame(self, height=260)
        self.log_frame.pack(fill="both", expand=True)

    # ── data ────────────────────────────────────────────────────

    def _current_subject(self):
        name = self.subject_var.get()
        return next((s for s in self.subjects if s["name"] == name), None)

    def _on_subject_change(self, _name=None):
        self._reload_summary()
        self._reload_log()

    def _reload_summary(self):
        subj = self._current_subject()
        if not subj:
            return
        pct = attendance_ctrl.get_percentage(self.user_id, subj["id"])

        if pct >= 80:
            color = "#27ae60"
        elif pct >= 75:
            color = "#e67e22"
        else:
            color = "#c0392b"

        self.pct_label.configure(text=f"{pct:.1f}%", text_color=color)

        if pct < 75:
            self.warning_label.configure(
                text="Warning: Below minimum attendance threshold"
            )
        else:
            self.warning_label.configure(text="")

    def _reload_log(self):
        for w in self.log_frame.winfo_children():
            w.destroy()

        subj = self._current_subject()
        if not subj:
            return

        records = attendance_ctrl.get_attendance_log(self.user_id, subj["id"])
        if not records:
            ctk.CTkLabel(self.log_frame, text="No records yet.",
                         text_color="gray").pack(pady=12)
            return

        for r in records:
            self._add_log_row(r)

    def _add_log_row(self, r):
        row = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        row.pack(fill="x", pady=2)

        ctk.CTkLabel(row,
                     text=_fmt_log_date(r["session_date"]),
                     width=120, anchor="w",
                     font=ctk.CTkFont(size=12)).pack(side="left")

        status = r["status"]
        ctk.CTkLabel(row,
                     text=_BADGE_LABEL.get(status, status),
                     fg_color=_BADGE_COLOR.get(status, "#888"),
                     text_color="white",
                     corner_radius=8,
                     width=80,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(side="left")

    # ── mark attendance popup ────────────────────────────────────

    def _open_mark_popup(self):
        subj = self._current_subject()
        if not subj:
            return
        _MarkAttendancePopup(self, self.user_id, subj, self.subjects,
                             on_save=self._on_subject_change)


class _MarkAttendancePopup(ctk.CTkToplevel):
    def __init__(self, parent, user_id, current_subject, subjects, on_save):
        super().__init__(parent)
        self.user_id  = user_id
        self.subjects = subjects
        self.on_save  = on_save
        self.title("Mark Attendance")
        self.geometry("360x280")
        self.resizable(False, False)
        self.grab_set()
        self._build(current_subject)

    def _build(self, current_subject):
        p = {"padx": 40, "pady": 6}

        ctk.CTkLabel(self, text="Subject").pack(anchor="w", **p)
        names = [s["name"] for s in self.subjects]
        self.subject_var = ctk.StringVar(value=current_subject["name"])
        ctk.CTkOptionMenu(self, values=names,
                          variable=self.subject_var, width=280).pack(**p)

        ctk.CTkLabel(self, text="Date").pack(anchor="w", **p)
        self.date_entry = ctk.CTkEntry(self, width=280)
        self.date_entry.insert(0, str(date.today()))
        self.date_entry.pack(**p)

        ctk.CTkLabel(self, text="Status").pack(anchor="w", **p)
        self.status_var = ctk.StringVar(value="Present")
        ctk.CTkSegmentedButton(
            self, values=["Present", "Absent", "Late"],
            variable=self.status_var, width=280,
        ).pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=2)
        ctk.CTkButton(self, text="Save", width=280,
                      command=self._save).pack(pady=(4, 0))

    def _save(self):
        subject_name = self.subject_var.get()
        subject_id   = next(
            (s["id"] for s in self.subjects if s["name"] == subject_name), None
        )
        session_date = self.date_entry.get().strip()
        status       = _STATUS_MAP[self.status_var.get()]

        try:
            attendance_ctrl.mark_attendance(
                self.user_id, subject_id, session_date, status
            )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))
