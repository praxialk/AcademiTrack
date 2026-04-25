import customtkinter as ctk
from controllers import auth

# Module-level session — imported by dashboard modules as `session.SESSION`
SESSION: dict = {}


def _center(win, w, h):
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    win.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")


class LoginWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("AcademiTrack")
        self.resizable(False, False)
        _center(self, 420, 520)
        self._build_ui()

    def _build_ui(self):
        # ── branding ────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="AcademiTrack",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(pady=(48, 2))
        ctk.CTkLabel(
            self,
            text="Academic Record Management",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        ).pack(pady=(0, 32))

        # ── fields ──────────────────────────────────────────────
        ctk.CTkLabel(self, text="Email", anchor="w").pack(
            anchor="w", padx=60
        )
        self.email_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="you@example.com"
        )
        self.email_entry.pack(pady=(4, 16))

        ctk.CTkLabel(self, text="Password", anchor="w").pack(
            anchor="w", padx=60
        )
        self.password_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="••••••••", show="*"
        )
        self.password_entry.pack(pady=(4, 4))

        # ── error label (hidden until needed) ───────────────────
        self.error_label = ctk.CTkLabel(
            self, text="", text_color="#e74c3c", font=ctk.CTkFont(size=12)
        )
        self.error_label.pack(pady=(4, 0))

        # ── login button ─────────────────────────────────────────
        ctk.CTkButton(
            self,
            text="Login",
            width=300,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2980b9",
            hover_color="#1a6fa0",
            command=self._on_login,
        ).pack(pady=(16, 0))

        # ── register link ────────────────────────────────────────
        link = ctk.CTkLabel(
            self,
            text="Don't have an account?  Register",
            font=ctk.CTkFont(size=12),
            text_color="#2980b9",
            cursor="hand2",
        )
        link.pack(pady=(20, 0))
        link.bind("<Button-1>", lambda _: self._open_register())

    def _on_login(self):
        email    = self.email_entry.get().strip()
        password = self.password_entry.get()

        if not email or not password:
            self.error_label.configure(text="Please enter your email and password.")
            return

        result = auth.login_user(email, password)
        if result is not None:
            SESSION.clear()
            SESSION.update(result)
            self.destroy()
            if result["role"] == "student":
                from views.student_dashboard import StudentDashboard
                StudentDashboard(result).mainloop()
            else:
                from views.lecturer_dashboard import LecturerDashboard
                LecturerDashboard(result).mainloop()
        else:
            self.error_label.configure(text="Invalid email or password.")

    def _open_register(self):
        RegisterWindow(self)


class RegisterWindow(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Create Account")
        self.resizable(False, False)
        self.grab_set()
        _center(self, 440, 580)
        self._build_ui()

    def _build_ui(self):
        ctk.CTkLabel(
            self,
            text="Create Account",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).pack(pady=(36, 4))
        ctk.CTkLabel(
            self,
            text="Join AcademiTrack today",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        ).pack(pady=(0, 24))

        p = {"pady": (4, 14)}

        ctk.CTkLabel(self, text="Full Name", anchor="w").pack(anchor="w", padx=70)
        self.name_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="Your full name"
        )
        self.name_entry.pack(**p)

        ctk.CTkLabel(self, text="Email", anchor="w").pack(anchor="w", padx=70)
        self.email_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="you@example.com"
        )
        self.email_entry.pack(**p)

        ctk.CTkLabel(self, text="Password", anchor="w").pack(anchor="w", padx=70)
        self.password_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="••••••••", show="*"
        )
        self.password_entry.pack(**p)

        ctk.CTkLabel(self, text="Confirm Password", anchor="w").pack(
            anchor="w", padx=70
        )
        self.confirm_entry = ctk.CTkEntry(
            self, width=300, placeholder_text="••••••••", show="*"
        )
        self.confirm_entry.pack(**p)

        ctk.CTkLabel(self, text="Role", anchor="w").pack(anchor="w", padx=70)
        self.role_var = ctk.StringVar(value="Student")
        ctk.CTkSegmentedButton(
            self,
            values=["Student", "Lecturer"],
            variable=self.role_var,
            width=300,
        ).pack(pady=(4, 4))

        # ── feedback label ───────────────────────────────────────
        self.feedback_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12)
        )
        self.feedback_label.pack(pady=(6, 0))

        # ── buttons ──────────────────────────────────────────────
        ctk.CTkButton(
            self,
            text="Create Account",
            width=300,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2980b9",
            hover_color="#1a6fa0",
            command=self._on_register,
        ).pack(pady=(10, 6))

        ctk.CTkButton(
            self,
            text="Back to Login",
            width=300,
            fg_color="transparent",
            border_width=1,
            command=self.destroy,
        ).pack()

    def _on_register(self):
        name     = self.name_entry.get().strip()
        email    = self.email_entry.get().strip()
        password = self.password_entry.get()
        confirm  = self.confirm_entry.get()
        role     = self.role_var.get().lower()   # "student" or "lecturer"

        if not all([name, email, password, confirm]):
            self._set_error("All fields are required.")
            return
        if password != confirm:
            self._set_error("Passwords do not match.")
            return

        try:
            auth.register_user(name, email, password, role)
        except ValueError as e:
            self._set_error(str(e))
            return
        except Exception as e:
            self._set_error(f"Registration failed: {e}")
            return

        # Show success then close
        self.feedback_label.configure(
            text="Account created! You can now log in.",
            text_color="#27ae60",
        )
        self.after(1500, self.destroy)

    def _set_error(self, message: str):
        self.feedback_label.configure(text=message, text_color="#e74c3c")
