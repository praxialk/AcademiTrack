import threading
import customtkinter as ctk
from datetime import date
from controllers import subject_ctrl, assignment_ctrl, attendance_ctrl

_SIDEBAR_W  = 200
_ACCENT     = "#2980b9"
_SIDEBAR_BG = "#1e2a38"
_SIDEBAR_FG = "#ecf0f1"

_NAV_ITEMS = [
    ("Dashboard",      "dashboard"),
    ("My Assignments", "assignments"),
    ("My Attendance",  "attendance"),
    ("My Subjects",    "subjects"),
    ("Reports",        "reports"),
    ("Settings",       "settings"),
]


class StudentDashboard(ctk.CTk):
    def __init__(self, user: dict):
        super().__init__()
        self.user = user
        self.title("AcademiTrack — Student")
        self.geometry("1100x680")
        self.minsize(900, 600)
        self._active_nav = "dashboard"
        self._build_layout()
        self._update_nav_highlight()
        self._show_dashboard()
        self.after(200, self._check_deadlines)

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
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(28, 4))
        ctk.CTkLabel(self.sidebar, text=self.user["name"],
                     text_color=_SIDEBAR_FG,
                     font=ctk.CTkFont(size=12, weight="bold"),
                     wraplength=160).pack(pady=(0, 2))
        ctk.CTkLabel(self.sidebar, text="Student",
                     text_color="#95a5a6",
                     font=ctk.CTkFont(size=10)).pack(pady=(0, 20))

        ctk.CTkFrame(self.sidebar, height=1,
                     fg_color="#2c3e50").pack(fill="x", padx=12, pady=(0, 14))

        self._nav_buttons = {}
        for label, key in _NAV_ITEMS:
            btn = ctk.CTkButton(
                self.sidebar, text=label, anchor="w",
                fg_color="transparent", hover_color="#2c3e50",
                text_color=_SIDEBAR_FG, font=ctk.CTkFont(size=13),
                height=40, corner_radius=8,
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
            height=40, corner_radius=8,
            command=self._logout,
        ).pack(fill="x", padx=10, pady=4, side="bottom")

    # ── navigation ───────────────────────────────────────────────

    def _navigate(self, key):
        self._active_nav = key
        self._update_nav_highlight()
        self._clear_main()
        dispatch = {
            "dashboard":   self._show_dashboard,
            "assignments": self._show_assignments,
            "attendance":  self._show_attendance,
            "subjects":    self._show_subjects,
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

    # ── dashboard home ───────────────────────────────────────────

    def _show_dashboard(self):
        scroll = ctk.CTkScrollableFrame(self.main, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=20)

        today = date.today().strftime("%A, %d %B %Y")
        ctk.CTkLabel(scroll,
                     text=f"Welcome back, {self.user['name'].split()[0]}!",
                     font=ctk.CTkFont(size=22, weight="bold")).pack(anchor="w")
        ctk.CTkLabel(scroll, text=today, text_color="gray",
                     font=ctk.CTkFont(size=13)).pack(anchor="w", pady=(2, 20))

        # placeholder frames — filled once the background thread finishes
        cards_frame  = ctk.CTkFrame(scroll, fg_color="transparent")
        cards_frame.pack(fill="x", pady=(0, 20))
        panels_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        panels_frame.pack(fill="both", expand=True)

        loading_lbl = ctk.CTkLabel(cards_frame, text="Loading stats…",
                                    text_color="gray", font=ctk.CTkFont(size=13))
        loading_lbl.pack(pady=20)

        def fetch():
            subjects  = subject_ctrl.get_subjects(self.user["id"])
            upcoming  = assignment_ctrl.get_upcoming(self.user["id"], days=7)
            att_data  = attendance_ctrl.get_all_percentages(self.user["id"])
            avg_att   = (round(sum(r["percentage"] for r in att_data) / len(att_data), 1)
                         if att_data else 0.0)
            submitted = assignment_ctrl.get_assignments(self.user["id"],
                                                        status_filter="submitted")

            def update():
                # guard: user may have navigated away before thread finished
                if not cards_frame.winfo_exists():
                    return

                loading_lbl.destroy()

                for col in range(4):
                    cards_frame.columnconfigure(col, weight=1, uniform="card")

                card_data = [
                    ("Subjects Enrolled",  str(len(subjects)),   "#2980b9"),
                    ("Upcoming Deadlines", str(len(upcoming)),
                     "#e67e22" if upcoming else "#27ae60"),
                    ("Avg Attendance",     f"{avg_att}%",
                     "#27ae60" if avg_att >= 75 else "#c0392b"),
                    ("Assignments Done",   str(len(submitted)),  "#8e44ad"),
                ]
                for col, (title, value, color) in enumerate(card_data):
                    self._stat_card(cards_frame, title, value, color, col)

                panels_frame.columnconfigure(0, weight=3)
                panels_frame.columnconfigure(1, weight=2)
                self._upcoming_panel(panels_frame, upcoming)
                self._attendance_panel(panels_frame, att_data)

            scroll.after(0, update)

        threading.Thread(target=fetch, daemon=True).start()

    def _stat_card(self, parent, title, value, color, col):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        card.grid(row=0, column=col, padx=6, pady=4, sticky="nsew")
        ctk.CTkLabel(card, text=value,
                     font=ctk.CTkFont(size=28, weight="bold"),
                     text_color=color).pack(pady=(18, 2))
        ctk.CTkLabel(card, text=title,
                     font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(0, 18))

    def _upcoming_panel(self, parent, upcoming):
        frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        frame.grid(row=0, column=0, padx=(0, 8), pady=4, sticky="nsew")
        ctk.CTkLabel(frame, text="Upcoming Deadlines",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8))
        if not upcoming:
            ctk.CTkLabel(frame, text="No upcoming deadlines.",
                         text_color="gray").pack(pady=20)
            return
        for a in upcoming[:8]:
            row = ctk.CTkFrame(frame, fg_color="#f9f9f9", corner_radius=6)
            row.pack(fill="x", padx=12, pady=3)
            ctk.CTkLabel(row, text=a["title"],
                         font=ctk.CTkFont(size=12), anchor="w",
                         wraplength=240).pack(side="left", padx=10, pady=8)
            try:
                due_str = a["due_date"].strftime("%-d %b")
            except Exception:
                due_str = str(a["due_date"])
            ctk.CTkLabel(row, text=due_str,
                         font=ctk.CTkFont(size=11),
                         text_color="#e67e22").pack(side="right", padx=10)

    def _attendance_panel(self, parent, att_data):
        frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        frame.grid(row=0, column=1, pady=4, sticky="nsew")
        ctk.CTkLabel(frame, text="Attendance by Subject",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(
            anchor="w", padx=16, pady=(14, 8))
        if not att_data:
            ctk.CTkLabel(frame, text="No attendance recorded.",
                         text_color="gray").pack(pady=20)
            return
        for r in att_data:
            pct   = r["percentage"]
            color = "#27ae60" if pct >= 80 else ("#e67e22" if pct >= 75 else "#c0392b")
            sf = ctk.CTkFrame(frame, fg_color="transparent")
            sf.pack(fill="x", padx=14, pady=5)
            ctk.CTkLabel(sf, text=r["subject_name"],
                         font=ctk.CTkFont(size=11), anchor="w",
                         wraplength=150).pack(anchor="w")
            bar_row = ctk.CTkFrame(sf, fg_color="transparent")
            bar_row.pack(fill="x")
            bar = ctk.CTkProgressBar(bar_row, height=8, progress_color=color)
            bar.set(min(pct / 100, 1.0))
            bar.pack(side="left", fill="x", expand=True, pady=2)
            ctk.CTkLabel(bar_row, text=f"{pct}%",
                         font=ctk.CTkFont(size=10), text_color=color,
                         width=42).pack(side="left", padx=(6, 0))

    # ── section views ────────────────────────────────────────────

    def _show_assignments(self):
        from views.assignments import AssignmentsView
        subjects = subject_ctrl.get_subjects(self.user["id"])
        ctk.CTkLabel(self.main, text="My Assignments",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(
            anchor="w", padx=24, pady=(20, 0))
        AssignmentsView(self.main, self.user["id"], subjects).pack(
            fill="both", expand=True, padx=16, pady=12)

    def _show_attendance(self):
        from views.attendance_student import AttendanceStudentView
        subjects = subject_ctrl.get_subjects(self.user["id"])
        ctk.CTkLabel(self.main, text="My Attendance",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(
            anchor="w", padx=24, pady=(20, 0))
        AttendanceStudentView(self.main, self.user["id"], subjects).pack(
            fill="both", expand=True, padx=16, pady=12)

    def _show_subjects(self):
        from views.subjects_view import SubjectsView
        SubjectsView(self.main, self.user["id"]).pack(
            fill="both", expand=True, padx=16, pady=12)

    def _show_reports(self):
        from views.reports_view import ReportsView
        ReportsView(self.main, self.user["id"], "student").pack(
            fill="both", expand=True, padx=16, pady=12)

    def _show_settings(self):
        from views.settings_view import SettingsView
        SettingsView(self.main, self.user["id"]).pack(
            fill="both", expand=True, padx=16, pady=12)

    # ── deadline popup ───────────────────────────────────────────

    def _check_deadlines(self):
        items = assignment_ctrl.check_deadlines(self.user["id"])
        if not items:
            return
        popup = ctk.CTkToplevel(self)
        popup.title("Upcoming Deadlines")
        popup.geometry("440x340")
        popup.grab_set()
        ctk.CTkLabel(popup, text="Deadline Reminder",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(pady=(20, 4))
        ctk.CTkLabel(popup, text="These assignments are due within 3 days:",
                     font=ctk.CTkFont(size=12), text_color="gray").pack(pady=(0, 10))
        scroll = ctk.CTkScrollableFrame(popup, height=180)
        scroll.pack(fill="both", expand=True, padx=20)
        for title, subject_name, due_date in items:
            row = ctk.CTkFrame(scroll, fg_color="#fff3cd", corner_radius=6)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=f"{title}  ({subject_name})",
                         font=ctk.CTkFont(size=12), anchor="w").pack(
                side="left", padx=10, pady=8)
            try:
                due_str = due_date.strftime("%-d %b %Y")
            except Exception:
                due_str = str(due_date)
            ctk.CTkLabel(row, text=due_str,
                         font=ctk.CTkFont(size=11),
                         text_color="#e67e22").pack(side="right", padx=10)
        ctk.CTkButton(popup, text="Dismiss", width=140,
                      command=popup.destroy).pack(pady=(12, 20))

    # ── logout ───────────────────────────────────────────────────

    def _logout(self):
        import views.login as session_mod
        session_mod.SESSION.clear()
        self.destroy()
        from views.login import LoginWindow
        LoginWindow().mainloop()
