import customtkinter as ctk
from datetime import datetime
from tkinter import messagebox
from controllers import assignment_ctrl
from controllers.csv_handler import import_csv, show_import_result, download_template

# status → (label text, background colour)
_STATUS_STYLE = {
    "pending":     ("Pending",     "#e67e22"),
    "in_progress": ("In Progress", "#2980b9"),
    "submitted":   ("Submitted",   "#27ae60"),
    "overdue":     ("Overdue",     "#c0392b"),
}


def _fmt_date(d):
    """date object → '14 Apr 2025'"""
    try:
        return d.strftime("%-d %b %Y")
    except Exception:
        return str(d)


class AssignmentsView(ctk.CTkFrame):
    def __init__(self, parent, user_id, subjects_list):
        super().__init__(parent, fg_color="transparent")
        self.user_id          = user_id
        self.subjects         = subjects_list
        self._subject_map     = {s["name"]: s["id"] for s in subjects_list}
        self.all_assignments  = []   # populated by refresh(); guard for _filter_local
        self._build_ui()
        self.refresh()

    # ── layout ──────────────────────────────────────────────────

    def _build_ui(self):
        # top bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(top, text="My Assignments",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="+ Add Assignment", width=140,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._open_add).pack(side="right", padx=(4, 0))
        ctk.CTkButton(top, text="Import CSV", width=110,
                      fg_color="transparent", border_width=1,
                      command=self._import_csv).pack(side="right", padx=4)
        ctk.CTkButton(top, text="Template", width=90,
                      fg_color="transparent", border_width=1,
                      command=self._download_template).pack(side="right", padx=4)

        # filter row
        frow = ctk.CTkFrame(self, fg_color="transparent")
        frow.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(frow, text="Subject:").pack(side="left", padx=(0, 4))
        subject_options = ["All"] + [s["name"] for s in self.subjects]
        self.filter_subject = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(frow, values=subject_options,
                          variable=self.filter_subject, width=160).pack(side="left", padx=(0, 12))

        ctk.CTkLabel(frow, text="Status:").pack(side="left", padx=(0, 4))
        self.filter_status = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(frow, values=["All", "pending", "in_progress", "submitted", "overdue"],
                          variable=self.filter_status, width=140).pack(side="left", padx=(0, 12))

        ctk.CTkButton(frow, text="Filter", width=80,
                      command=self.refresh).pack(side="left", padx=(0, 14))

        # live search — filters client-side, no new DB query per keystroke
        self.search_var = ctk.StringVar()
        search_e = ctk.CTkEntry(frow, textvariable=self.search_var,
                                width=220, placeholder_text="Search assignments...")
        search_e.pack(side="left")
        search_e.bind("<KeyRelease>", lambda _e: self._filter_local())

        # scrollable list
        self.scroll = ctk.CTkScrollableFrame(self)
        self.scroll.pack(fill="both", expand=True)

    # ── data ────────────────────────────────────────────────────

    def refresh(self):
        """Fetch from DB (runs on filter button or initial load), then render."""
        subj_name = self.filter_subject.get()
        status    = self.filter_status.get()
        self.all_assignments = assignment_ctrl.get_assignments(
            self.user_id,
            subject_id=self._subject_map.get(subj_name) if subj_name != "All" else None,
            status_filter=status if status != "All" else None,
        )
        # reset search box so it stays consistent with the new DB result set
        self.search_var.set("")
        self._render_rows(self.all_assignments)

    def _filter_local(self):
        """Client-side filter on already-loaded list — no DB query."""
        query = self.search_var.get().lower().strip()
        if not query:
            self._render_rows(self.all_assignments)
            return
        filtered = [
            r for r in self.all_assignments
            if query in r["title"].lower()
            or query in (r["subject_name"] or "").lower()
        ]
        self._render_rows(filtered)

    def _render_rows(self, rows):
        for w in self.scroll.winfo_children():
            w.destroy()
        if not rows:
            ctk.CTkLabel(self.scroll, text="No assignments found.",
                         text_color="gray").pack(pady=20)
            return
        for r in rows:
            self._add_row(r)

    def _add_row(self, r):
        row_frame = ctk.CTkFrame(self.scroll, corner_radius=8)
        row_frame.pack(fill="x", pady=4, padx=2)

        # left: title + subject
        info = ctk.CTkFrame(row_frame, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, padx=12, pady=10)
        ctk.CTkLabel(info, text=r["title"],
                     font=ctk.CTkFont(size=14, weight="bold"),
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(info, text=r["subject_name"] or "No subject",
                     font=ctk.CTkFont(size=12),
                     text_color="gray", anchor="w").pack(fill="x")

        # middle: due date
        ctk.CTkLabel(row_frame,
                     text=f"Due: {_fmt_date(r['due_date'])}",
                     font=ctk.CTkFont(size=12),
                     width=130).pack(side="left", padx=8)

        # status badge
        label, color = _STATUS_STYLE.get(r["status"], (r["status"], "#888888"))
        ctk.CTkLabel(row_frame, text=label,
                     fg_color=color, text_color="white",
                     corner_radius=10, width=90,
                     font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=8)

        # edit / delete
        ctk.CTkButton(row_frame, text="Edit", width=55,
                      fg_color="transparent", border_width=1,
                      command=lambda rec=r: self._open_edit(rec)).pack(side="left", padx=4)
        ctk.CTkButton(row_frame, text="Delete", width=60,
                      fg_color="#c0392b", hover_color="#a93226",
                      command=lambda rid=r["id"]: self._delete(rid)).pack(side="left", padx=(0, 10))

    # ── CSV ─────────────────────────────────────────────────────

    def _download_template(self):
        download_template(
            ["title", "subject", "due_date", "description"],
            "assignments_template.csv",
        )

    def _import_csv(self):
        # build a case-insensitive lookup: lower(name) → subject dict
        subj_lookup = {s["name"].lower(): s for s in self.subjects}

        def row_processor(row):
            name_key = row["subject"].strip().lower()
            subj = subj_lookup.get(name_key)
            if subj is None:
                raise ValueError(f"Subject '{row['subject']}' not found")
            try:
                due_date = datetime.strptime(row["due_date"].strip(), "%Y-%m-%d").date()
            except ValueError:
                raise ValueError(f"due_date '{row['due_date']}' must be YYYY-MM-DD")
            assignment_ctrl.add_assignment(
                self.user_id,
                subj["id"],
                row["title"].strip(),
                row.get("description", "").strip(),
                due_date,
            )

        success, errors = import_csv(
            ["title", "subject", "due_date"],
            row_processor,
        )
        show_import_result(self, success, errors)
        self.refresh()

    # ── actions ─────────────────────────────────────────────────

    def _delete(self, assignment_id):
        if messagebox.askyesno("Confirm", "Delete this assignment?"):
            assignment_ctrl.delete_assignment(assignment_id, self.user_id)
            self.refresh()

    def _open_add(self):
        _AssignmentFormPopup(self, self.user_id, self.subjects,
                             on_save=self.refresh)

    def _open_edit(self, record):
        _AssignmentFormPopup(self, self.user_id, self.subjects,
                             on_save=self.refresh, record=record)


# ── popup form (shared by add and edit) ─────────────────────────

class _AssignmentFormPopup(ctk.CTkToplevel):
    def __init__(self, parent, user_id, subjects, on_save, record=None):
        super().__init__(parent)
        self.user_id  = user_id
        self.subjects = subjects
        self.on_save  = on_save
        self.record   = record          # None → add mode, dict → edit mode
        self.title("Edit Assignment" if record else "Add Assignment")
        self.geometry("400x460")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        r = self.record or {}
        p = {"padx": 40, "pady": 4}

        ctk.CTkLabel(self, text="Title").pack(anchor="w", **p)
        self.title_entry = ctk.CTkEntry(self, width=320)
        self.title_entry.insert(0, r.get("title", ""))
        self.title_entry.pack(**p)

        ctk.CTkLabel(self, text="Subject").pack(anchor="w", **p)
        names = [s["name"] for s in self.subjects] or ["(no subjects)"]
        current_name = next(
            (s["name"] for s in self.subjects if s["id"] == r.get("subject_id")),
            names[0],
        )
        self.subject_var = ctk.StringVar(value=current_name)
        ctk.CTkOptionMenu(self, values=names,
                          variable=self.subject_var, width=320).pack(**p)

        ctk.CTkLabel(self, text="Description").pack(anchor="w", **p)
        self.desc_box = ctk.CTkTextbox(self, width=320, height=68)
        self.desc_box.insert("1.0", r.get("description") or "")
        self.desc_box.pack(**p)

        ctk.CTkLabel(self, text="Due Date (YYYY-MM-DD)").pack(anchor="w", **p)
        self.due_entry = ctk.CTkEntry(self, width=320,
                                       placeholder_text="2025-12-31")
        self.due_entry.insert(0, str(r.get("due_date", "")))
        self.due_entry.pack(**p)

        ctk.CTkLabel(self, text="Status").pack(anchor="w", **p)
        self.status_var = ctk.StringVar(value=r.get("status", "pending"))
        ctk.CTkOptionMenu(self, values=["pending", "in_progress", "submitted", "overdue"],
                          variable=self.status_var, width=320).pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=4)
        ctk.CTkButton(self, text="Save", width=320,
                      command=self._save).pack(pady=(4, 0))

    def _save(self):
        title = self.title_entry.get().strip()
        due   = self.due_entry.get().strip()
        desc  = self.desc_box.get("1.0", "end").strip()

        if not title:
            self.err.configure(text="Title is required.")
            return
        try:
            datetime.strptime(due, "%Y-%m-%d")
        except ValueError:
            self.err.configure(text="Due date must be YYYY-MM-DD.")
            return

        subject_id = next(
            (s["id"] for s in self.subjects if s["name"] == self.subject_var.get()),
            None,
        )
        status = self.status_var.get()

        try:
            if self.record:
                assignment_ctrl.update_assignment(
                    self.record["id"], self.user_id,
                    title, desc, due, status,
                )
            else:
                assignment_ctrl.add_assignment(
                    self.user_id, subject_id, title, desc, due,
                )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))


# ── thin Toplevel wrapper (used by dashboards) ───────────────────

class AssignmentsWindow(ctk.CTkToplevel):
    def __init__(self, parent, user_id):
        super().__init__(parent)
        self.title("Assignments")
        self.geometry("860x640")
        self.grab_set()
        from controllers.subject_ctrl import get_subjects
        subjects = get_subjects(user_id)
        view = AssignmentsView(self, user_id, subjects)
        view.pack(fill="both", expand=True, padx=16, pady=12)
