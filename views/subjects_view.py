import customtkinter as ctk
from controllers import subject_ctrl, assignment_ctrl, attendance_ctrl


class SubjectsView(ctk.CTkFrame):
    def __init__(self, parent, user_id):
        super().__init__(parent, fg_color="transparent")
        self.user_id = user_id
        self._build_ui()
        self.refresh()

    # ── layout ───────────────────────────────────────────────────

    def _build_ui(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(top, text="My Subjects",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="+ Add Subject", width=130,
                      fg_color="#2980b9", hover_color="#1a6fa0",
                      command=self._open_add).pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True)
        self.scroll.columnconfigure(0, weight=1)
        self.scroll.columnconfigure(1, weight=1)

    # ── data ─────────────────────────────────────────────────────

    def refresh(self):
        for w in self.scroll.winfo_children():
            w.destroy()

        subjects = subject_ctrl.get_subjects(self.user_id)
        att_lookup = {
            r["subject_id"]: r["percentage"]
            for r in attendance_ctrl.get_all_percentages(self.user_id)
        }

        if not subjects:
            ctk.CTkLabel(self.scroll, text="No subjects yet. Add your first one!",
                         text_color="gray",
                         font=ctk.CTkFont(size=14)).grid(
                row=0, column=0, columnspan=2, pady=60)
            return

        for i, s in enumerate(subjects):
            asgn_count = len(assignment_ctrl.get_assignments(self.user_id, subject_id=s["id"]))
            att_pct    = att_lookup.get(s["id"])
            self._add_card(s, asgn_count, att_pct, i)

    # ── card ─────────────────────────────────────────────────────

    def _add_card(self, subject, asgn_count, att_pct, idx):
        card = ctk.CTkFrame(self.scroll, fg_color="white", corner_radius=12,
                            border_width=2, border_color="#e8e8e8")
        card.grid(row=idx // 2, column=idx % 2, padx=10, pady=10, sticky="nsew")

        def _enter(e, c=card): c.configure(border_color="#2980b9")
        def _leave(e, c=card): c.configure(border_color="#e8e8e8")
        card.bind("<Enter>", _enter)
        card.bind("<Leave>", _leave)

        # name
        name_lbl = ctk.CTkLabel(card, text=subject["name"],
                                 font=ctk.CTkFont(size=15, weight="bold"),
                                 anchor="w", wraplength=240)
        name_lbl.pack(anchor="w", padx=16, pady=(16, 2))
        name_lbl.bind("<Enter>", _enter)
        name_lbl.bind("<Leave>", _leave)

        # code
        code_lbl = ctk.CTkLabel(card, text=subject["code"] or "No code",
                                  font=ctk.CTkFont(size=12), text_color="gray",
                                  anchor="w")
        code_lbl.pack(anchor="w", padx=16, pady=(0, 8))
        code_lbl.bind("<Enter>", _enter)
        code_lbl.bind("<Leave>", _leave)

        # semester pill
        if subject["semester"]:
            sem_lbl = ctk.CTkLabel(card, text=subject["semester"],
                                    fg_color="#2980b9", text_color="white",
                                    corner_radius=10, font=ctk.CTkFont(size=10))
            sem_lbl.pack(anchor="w", padx=16, pady=(0, 10))
            sem_lbl.bind("<Enter>", _enter)
            sem_lbl.bind("<Leave>", _leave)

        # stat badges
        badge_row = ctk.CTkFrame(card, fg_color="transparent")
        badge_row.pack(anchor="w", padx=16, pady=(0, 12))
        badge_row.bind("<Enter>", _enter)
        badge_row.bind("<Leave>", _leave)

        asgn_lbl = ctk.CTkLabel(badge_row,
                                  text=f"{asgn_count} assignment{'s' if asgn_count != 1 else ''}",
                                  fg_color="#f0f4f8", text_color="#2980b9",
                                  corner_radius=8, font=ctk.CTkFont(size=10))
        asgn_lbl.pack(side="left", padx=(0, 6))
        asgn_lbl.bind("<Enter>", _enter)
        asgn_lbl.bind("<Leave>", _leave)

        if att_pct is not None:
            att_color = "#27ae60" if att_pct >= 75 else "#c0392b"
            att_lbl = ctk.CTkLabel(badge_row, text=f"{att_pct}% attendance",
                                    fg_color="#f0f4f8", text_color=att_color,
                                    corner_radius=8, font=ctk.CTkFont(size=10))
            att_lbl.pack(side="left")
            att_lbl.bind("<Enter>", _enter)
            att_lbl.bind("<Leave>", _leave)

        # divider
        ctk.CTkFrame(card, height=1, fg_color="#e8e8e8").pack(fill="x", padx=12, pady=(0, 8))

        # action buttons
        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.pack(fill="x", padx=12, pady=(0, 14))
        btn_row.bind("<Enter>", _enter)
        btn_row.bind("<Leave>", _leave)

        ctk.CTkButton(btn_row, text="Edit", width=80,
                      fg_color="transparent", border_width=1,
                      font=ctk.CTkFont(size=11),
                      command=lambda s=subject: self._open_edit(s)).pack(side="left", padx=(0, 6))
        ctk.CTkButton(btn_row, text="Delete", width=80,
                      fg_color="#c0392b", hover_color="#a93226",
                      font=ctk.CTkFont(size=11),
                      command=lambda sid=subject["id"]: self._delete(sid)).pack(side="left")

    # ── actions ──────────────────────────────────────────────────

    def _open_add(self):
        _SubjectFormPopup(self, self.user_id, on_save=self.refresh)

    def _open_edit(self, subject):
        _SubjectFormPopup(self, self.user_id, on_save=self.refresh, record=subject)

    def _delete(self, subject_id):
        from tkinter import messagebox
        if messagebox.askyesno("Confirm", "Delete this subject and all its data?"):
            subject_ctrl.delete_subject(subject_id, self.user_id)
            self.refresh()


# ── add / edit popup ──────────────────────────────────────────────

class _SubjectFormPopup(ctk.CTkToplevel):
    def __init__(self, parent, user_id, on_save, record=None):
        super().__init__(parent)
        self.user_id = user_id
        self.on_save = on_save
        self.record  = record
        self.title("Edit Subject" if record else "Add Subject")
        self.geometry("380x300")
        self.resizable(False, False)
        self.grab_set()
        self._build()

    def _build(self):
        r = self.record or {}
        p = {"padx": 40, "pady": 6}

        ctk.CTkLabel(self, text="Subject Name").pack(anchor="w", **p)
        self.name_e = ctk.CTkEntry(self, width=300)
        self.name_e.insert(0, r.get("name", ""))
        self.name_e.pack(**p)

        ctk.CTkLabel(self, text="Code (optional)").pack(anchor="w", **p)
        self.code_e = ctk.CTkEntry(self, width=300)
        self.code_e.insert(0, r.get("code") or "")
        self.code_e.pack(**p)

        ctk.CTkLabel(self, text="Semester (optional)").pack(anchor="w", **p)
        self.sem_e = ctk.CTkEntry(self, width=300,
                                   placeholder_text="e.g. Semester 2 2025")
        self.sem_e.insert(0, r.get("semester") or "")
        self.sem_e.pack(**p)

        self.err = ctk.CTkLabel(self, text="", text_color="red")
        self.err.pack(pady=4)
        ctk.CTkButton(self,
                      text="Save" if self.record else "Add Subject",
                      width=300, command=self._save).pack()

    def _save(self):
        name = self.name_e.get().strip()
        if not name:
            self.err.configure(text="Subject name is required.")
            return
        try:
            if self.record:
                subject_ctrl.update_subject(
                    self.record["id"], name,
                    self.code_e.get().strip(),
                    self.sem_e.get().strip(),
                )
            else:
                subject_ctrl.add_subject(
                    self.user_id, name,
                    self.code_e.get().strip(),
                    self.sem_e.get().strip(),
                )
            self.on_save()
            self.destroy()
        except Exception as e:
            self.err.configure(text=str(e))
