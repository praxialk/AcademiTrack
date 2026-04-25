import customtkinter as ctk
from datetime import date
from controllers import subject_ctrl, assignment_ctrl, grade_ctrl, attendance_ctrl

_SIDEBAR_W  = 220
_ACCENT     = "#2980b9"
_SIDEBAR_BG = "#1e2a38"
_SIDEBAR_FG = "#ecf0f1"

_NAV_ITEMS = [
    ("Dashboard",            "dashboard"),
    ("My Subjects",          "subjects"),
    ("Students",             "students"),
    ("Attendance",           "attendance"),
    ("Assignments & Grades", "assignments"),
    ("Reports",              "reports"),
    ("Settings",             "settings"),
]


class LecturerDashboard(ctk.CTk):
    def __init__(self, user: dict):
        super().__init__()
        self.user = user
        self.title("AcademiTrack — Lecturer")
        self.geometry("1200x720")
        self.minsize(1000, 620)
        self._subjects      = subject_ctrl.get_subjects(self.user["id"])
        self._active_subj   = self._subjects[0] if self._subjects else None
        self._active_nav    = "dashboard"
        self._build_layout()
        self._update_nav_highlight()
        self._show_dashboard()

    # ── layout ───────────────────────────────────────────────────

    def _build_layout(self):
        self.sidebar = ctk.CTkFrame(self, width=_SIDEBAR_W, fg_color=_SIDEBAR_BG,
                                    corner_radius=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self._build_sidebar()

        self.main = ctk.CTkFrame(self, fg_color="#f0f4f8", corner_radius=0)
        self.main.pack(side="left", fill="both", expand=True)

    def _build_sidebar(self):
        initials = "".join(p[0].upper() for p in self.user["name"].split()[:2])
        ctk.CTkLabel(self.sidebar, text=initials,
                     fg_color=_ACCENT, text_color="white",
                     corner_radius=20, width=40, height=40,
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(24, 4))
        ctk.CTkLabel(self.sidebar, text=self.user["name"],
                     text_color=_SIDEBAR_FG,
                     font=ctk.CTkFont(size=12, weight="bold"),
                     wraplength=180).pack(pady=(0, 2))
        ctk.CTkLabel(self.sidebar, text="Lecturer",
                     text_color="#95a5a6",
                     font=ctk.CTkFont(size=10)).pack(pady=(0, 12))

        ctk.CTkFrame(self.sidebar, height=1,
                     fg_color="#2c3e50").pack(fill="x", padx=12, pady=(0, 8))

        # subject selector
        ctk.CTkLabel(self.sidebar, text="SUBJECT",
                     text_color="#7f8c8d",
                     font=ctk.CTkFont(size=9)).pack(anchor="w", padx=14, pady=(0, 4))
        if self._subjects:
            names = [s["name"] for s in self._subjects]
            self._sub_var = ctk.StringVar(value=self._active_subj["name"])
            ctk.CTkOptionMenu(
                self.sidebar, values=names, variable=self._sub_var,
                width=196, fg_color="#2c3e50", button_color="#34495e",
                dropdown_fg_color="#1e2a38", text_color=_SIDEBAR_FG,
                command=self._on_subject_change,
            ).pack(padx=12, pady=(0, 4))
        else:
            ctk.CTkLabel(self.sidebar, text="No subjects yet.",
                         text_color="gray",
                         font=ctk.CTkFont(size=11)).pack(padx=14, pady=(0, 4))

        ctk.CTkButton(
            self.sidebar, text="+ Add Subject", width=196,
            fg_color="transparent", border_width=1,
            border_color="#34495e", text_color=_SIDEBAR_FG,
            hover_color="#2c3e50", height=30,
            font=ctk.CTkFont(size=11),
            command=self._open_add_subject,
        ).pack(padx=12, pady=(0, 10))

        ctk.CTkFrame(self.sidebar, height=1,
                     fg_color="#2c3e50").pack(fill="x", padx=12, pady=(0, 10))

        # nav buttons
        self._nav_buttons = {}
        for label, key in _NAV_ITEMS:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w",
                fg_color="transparent", hover_color="#2c3e50",
                text_color=_SIDEBAR_FG, font=ctk.CTkFont(size=13),
                height=38, corner_radius=8,
                command=lambda k=key: self._navigate(k),
            )
            btn.pack(fill="x", padx=10, pady=2)
            self._nav_buttons[key] = btn

        ctk.CTkFrame(self.sidebar, height=1,
                     fg_color="#2c3e50").pack(fill="x", padx=12, pady=(8, 4), side="bottom")
        ctk.CTkButton(
            self.sidebar, text="Logout", anchor="w",
            fg_color="transparent", hover_color="#c0392b",
            text_color="#e74c3c", font=ctk.CTkFont(size=13),
            height=38, corner_radius=8,
            command=self._logout,
        ).pack(fill="x", padx=10, pady=4, side="bottom")

    # ── navigation ───────────────────────────────────────────────

    def _on_subject_change(self, name=None):
        self._active_subj = next(
            (s for s in self._subjects if s["name"] == self._sub_var.get()), None
        )
        self._navigate(self._active_nav)

    def _navigate(self, key):
        self._active_nav = key
        self._update_nav_highlight()
        self._clear_main()
        dispatch = {
            "dashboard":   self._show_dashboard,
            "subjects":    self._show_subjects,
            "students":    self._show_students,
            "attendance":  self._show_attendance,
            "assignments": self._show_assignments,
            "reports":     self._show_reports,
            "settings":    self._show_settings,
        }
        dispatch[key]()

    def _update_nav_highlight(self):
        for key, btn in self._nav_buttons.items():
            if key == self._active_nav:
                btn.configure(fg_color="#2c3e50", text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=_SIDEBAR_FG)

    def _clear_main(self):
        for w in self.main.winfo_children():
            w.destroy()

    def _students_for_active(self):
        if not self._active_subj:
            return []
        return subject_ctrl.get_students_for_subject(
            self._active_subj["id"], self.user["id"]
        )

    # ── dashboard home ───────────────────────────────────────────

    def _show_dashboard(self):
        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        today = date.today().strftime("%A, %d %B %Y")
        ctk.CTkLabel(scroll,
                     text=f"Welcome, {self.user['name'].split()[0]}!",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(scroll, text=today, text_color="gray",
                     font=ctk.CTkFont(size=13)).pack(anchor="w", pady=(2, 20))

        if not self._subjects:
            ctk.CTkLabel(scroll,
                         text="No subjects yet. Use \"+ Add Subject\" in the sidebar.",
                         text_color="gray",
                         font=ctk.CTkFont(size=14)).pack(pady=60)
            return

        subj     = self._active_subj
        students = self._students_for_active()
        summary  = grade_ctrl.get_grade_summary(self.user["id"], subj["id"])
        at_risk  = attendance_ctrl.get_at_risk_students(self.user["id"], subj["id"])
        assign   = assignment_ctrl.get_assignments(self.user["id"], subject_id=subj["id"])

        ctk.CTkLabel(scroll, text=subj["name"],
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=_ACCENT).pack(anchor="w", pady=(0, 10))

        # stat cards
        cards = ctk.CTkFrame(scroll, fg_color="transparent")
        cards.pack(fill="x", pady=(0, 20))
        for col in range(4):
            cards.columnconfigure(col, weight=1, uniform="card")

        card_data = [
            ("Students",     str(len(students)),         "#2980b9"),
            ("Assignments",  str(len(assign)),           "#8e44ad"),
            ("At Risk",      str(len(at_risk)),          "#c0392b" if at_risk else "#27ae60"),
            ("Avg Grade",    f"{summary['avg_grade']}",  "#27ae60"),
        ]
        for col, (title, value, color) in enumerate(card_data):
            self._stat_card(cards, title, value, color, col)

        # two-panel row
        panels = ctk.CTkFrame(scroll, fg_color="transparent")
        panels.pack(fill="both", expand=True)
        panels.columnconfigure(0, weight=3)
        panels.columnconfigure(1, weight=2)

        self._at_risk_panel(panels, at_risk)
        self._assignments_panel(panels, assign)

    def _stat_card(self, parent, title, value, color, col):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        card.grid(row=0, column=col, padx=6, pady=4, sticky="nsew")
        ctk.CTkLabel(card, text=value,
                     font=ctk.CTkFont(size=28, weight="bold"),
                     text_color=color).pack(pady=(18, 2))
        ctk.CTkLabel(card, text=title,
                     font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0, 18))

    def _at_risk_panel(self, parent, at_risk):
        frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        frame.grid(row=0, column=0, padx=(0, 8), pady=4, sticky="nsew")
        ctk.CTkLabel(frame, text="At-Risk Students (< 75%)",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#c0392b").pack(anchor="w", padx=16, pady=(14, 8))
        if not at_risk:
            ctk.CTkLabel(frame, text="No students at risk — great!",
                         text_color="#27ae60").pack(pady=20)
        else:
            sf = ctk.CTkScrollableFrame(frame, height=180, fg_color="transparent")
            sf.pack(fill="both", expand=True, padx=12, pady=(0, 12))
            for s in at_risk:
                row = ctk.CTkFrame(sf, fg_color="#fff3cd", corner_radius=6)
                row.pack(fill="x", pady=2)
                ctk.CTkLabel(row,
                             text=f"{s['index_no'] or '—'}  {s['student_name']}",
                             font=ctk.CTkFont(size=11), anchor="w").pack(
                    side="left", padx=10, pady=6)
                ctk.CTkLabel(row, text=f"{s['percentage']}%",
                             font=ctk.CTkFont(size=11, weight="bold"),
                             text_color="#c0392b").pack(side="right", padx=10)

    def _assignments_panel(self, parent, assignments):
        frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        frame.grid(row=0, column=1, pady=4, sticky="nsew")
        ctk.CTkLabel(frame, text="Recent Assignments",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8))
        if not assignments:
            ctk.CTkLabel(frame, text="No assignments yet.",
                         text_color="gray").pack(pady=20)
        else:
            sf = ctk.CTkScrollableFrame(frame, height=180, fg_color="transparent")
            sf.pack(fill="both", expand=True, padx=12, pady=(0, 12))
            for a in assignments[:8]:
                row = ctk.CTkFrame(sf, fg_color="#f9f9f9", corner_radius=6)
                row.pack(fill="x", pady=2)
                ctk.CTkLabel(row, text=a["title"],
                             font=ctk.CTkFont(size=11), anchor="w",
                             wraplength=180).pack(side="left", padx=10, pady=6)
                try:
                    due = a["due_date"].strftime("%-d %b")
                except Exception:
                    due = str(a["due_date"])
                ctk.CTkLabel(row, text=due,
                             font=ctk.CTkFont(size=10),
                             text_color="gray").pack(side="right", padx=10)

    # ── section views ────────────────────────────────────────────

    def _show_subjects(self):
        from views.subjects_view import SubjectsView

        def _on_refresh():
            self._reload_subjects()
            for w in self.sidebar.winfo_children():
                w.destroy()
            self._build_sidebar()
            self._update_nav_highlight()

        view = SubjectsView(self.main, self.user["id"])
        # hook into SubjectsView's refresh so sidebar subject list stays in sync
        _orig_refresh = view.refresh

        def _patched_refresh():
            _orig_refresh()
            _on_refresh()

        view.refresh = _patched_refresh
        view.pack(fill="both", expand=True, padx=16, pady=12)

    def _show_students(self):
        if not self._active_subj:
            self._no_subject_msg()
            return
        from views.students import StudentsView
        StudentsView(
            self.main,
            self.user["id"],
            self._active_subj["id"],
            self._active_subj["name"],
        ).pack(fill="both", expand=True, padx=16, pady=12)

    def _show_attendance(self):
        if not self._active_subj:
            self._no_subject_msg()
            return
        from views.attendance_lecturer import AttendanceLecturerView
        AttendanceLecturerView(
            self.main,
            self.user["id"],
            self._active_subj["id"],
            self._students_for_active(),
        ).pack(fill="both", expand=True, padx=16, pady=12)

    def _show_assignments(self):
        if not self._active_subj:
            self._no_subject_msg()
            return
        from views.assignments_lecturer import AssignmentsLecturerView
        AssignmentsLecturerView(
            self.main,
            self.user["id"],
            self._active_subj["id"],
            self._students_for_active(),
        ).pack(fill="both", expand=True, padx=16, pady=12)

    def _no_subject_msg(self):
        frame = ctk.CTkFrame(self.main, fg_color="transparent")
        frame.pack(fill="both", expand=True)
        ctk.CTkLabel(frame, text="No subject selected.",
                     text_color="gray",
                     font=ctk.CTkFont(size=14)).pack(pady=(80, 12))
        ctk.CTkButton(frame, text="+ Add Subject",
                      fg_color=_ACCENT, hover_color="#1a6fa0",
                      command=self._open_add_subject).pack()

    def _show_reports(self):
        from views.reports_view import ReportsView
        ReportsView(self.main, self.user["id"], "lecturer").pack(
            fill="both", expand=True, padx=16, pady=12)

    def _show_settings(self):
        from views.settings_view import SettingsView
        SettingsView(self.main, self.user["id"]).pack(
            fill="both", expand=True, padx=16, pady=12)

    # ── subject management ────────────────────────────────────────

    def _open_add_subject(self):
        _SubjectFormPopup(self, self.user["id"], on_save=self._on_subject_added)

    def _on_subject_added(self):
        self._reload_subjects()
        # rebuild sidebar to show updated dropdown
        for w in self.sidebar.winfo_children():
            w.destroy()
        self._build_sidebar()
        self._update_nav_highlight()
        self._navigate(self._active_nav)

    def _reload_subjects(self):
        self._subjects    = subject_ctrl.get_subjects(self.user["id"])
        self._active_subj = self._subjects[0] if self._subjects else None

    # ── logout ───────────────────────────────────────────────────

    def _logout(self):
        import views.login as session_mod
        session_mod.SESSION.clear()
        self.destroy()
        from views.login import LoginWindow
        LoginWindow().mainloop()


# ── add subject popup ─────────────────────────────────────────────

class _SubjectFormPopup(ctk.CTkToplevel):
    def __init__(self, parent, user_id, on_save):
        super().__init__(parent)
        self.user_id = user_id
        self.on_save = on_save
        self.title("Add Subject")
        self.geometry("360x280")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        p = {"padx": 40, "pady": 5}
        ctk.CTkLabel(self, text="Subject Name").pack(anchor="w", **p)
        self.name_e = ctk.CTkEntry(self, width=280)
        self.name_e.pack(**p)

        ctk.CTkLabel(self, text="Code (optional)").pack(anchor="w", **p)
        self.code_e = ctk.CTkEntry(self, width=280)
        self.code_e.pack(**p)

        ctk.CTkLabel(self, text="Semester (optional)").pack(anchor="w", **p)
        self.sem_e = ctk.CTkEntry(self, width=280)
        self.sem_e.pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=2)
        ctk.CTkButton(self, text="Add Subject", width=280,
                      command=self._save).pack(pady=(4, 0))

    def _save(self):
        name = self.name_e.get().strip()
        if not name:
            self.err.configure(text="Name is required.")
            return
        try:
            subject_ctrl.add_subject(
                self.user_id, name,
                self.code_e.get().strip(),
                self.sem_e.get().strip(),
            )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))
