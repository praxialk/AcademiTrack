import customtkinter as ctk
from controllers import auth as auth_ctrl
import views.login as session_mod


class SettingsView(ctk.CTkFrame):
    def __init__(self, parent, user_id):
        super().__init__(parent, fg_color="transparent")
        self.user_id = user_id
        self._build_ui()

    # ── outer scroll ─────────────────────────────────────────────

    def _build_ui(self):
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        ctk.CTkLabel(scroll, text="Settings",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(
            anchor="w", pady=(0, 20))

        self._build_profile(scroll)
        self._divider(scroll)
        self._build_password(scroll)
        self._divider(scroll)
        self._build_preferences(scroll)
        self._divider(scroll)
        self._build_account(scroll)

    # ── helpers ──────────────────────────────────────────────────

    def _divider(self, parent):
        ctk.CTkFrame(parent, height=1, fg_color="#e0e0e0").pack(
            fill="x", pady=14)

    def _card(self, parent, title):
        card = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
        card.pack(fill="x", pady=(0, 4))
        ctk.CTkLabel(card, text=title,
                     font=ctk.CTkFont(size=14, weight="bold")).pack(
            anchor="w", padx=20, pady=(16, 12))
        return card

    # ── profile ──────────────────────────────────────────────────

    def _build_profile(self, parent):
        card = self._card(parent, "Profile")
        p    = {"padx": 20, "pady": 4}

        name     = session_mod.SESSION.get("name", "User")
        initials = "".join(part[0].upper() for part in name.split()[:2])

        ctk.CTkLabel(card, text=initials,
                     fg_color="#2980b9", text_color="white",
                     corner_radius=30, width=60, height=60,
                     font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(0, 14))

        ctk.CTkLabel(card, text="Display Name", anchor="w").pack(anchor="w", **p)
        self.name_e = ctk.CTkEntry(card, width=360)
        self.name_e.insert(0, name)
        self.name_e.pack(anchor="w", **p)

        self._profile_msg = ctk.CTkLabel(card, text="", font=ctk.CTkFont(size=11))
        self._profile_msg.pack(anchor="w", padx=20, pady=(2, 0))

        ctk.CTkButton(card, text="Update Profile", width=160,
                      command=self._save_profile).pack(
            anchor="w", padx=20, pady=(8, 20))

    def _save_profile(self):
        name = self.name_e.get().strip()
        if not name:
            self._profile_msg.configure(text="Name is required.", text_color="red")
            return
        try:
            auth_ctrl.update_profile(self.user_id, name)
            session_mod.SESSION["name"] = name
            self._profile_msg.configure(text="Profile updated.", text_color="#27ae60")
        except Exception as e:
            self._profile_msg.configure(text=str(e), text_color="red")

    # ── password ─────────────────────────────────────────────────

    def _build_password(self, parent):
        card = self._card(parent, "Change Password")
        p    = {"padx": 20, "pady": 4}

        ctk.CTkLabel(card, text="Current Password", anchor="w").pack(anchor="w", **p)
        self.old_pw = ctk.CTkEntry(card, width=360, show="*")
        self.old_pw.pack(anchor="w", **p)

        ctk.CTkLabel(card, text="New Password", anchor="w").pack(anchor="w", **p)
        self.new_pw = ctk.CTkEntry(card, width=360, show="*")
        self.new_pw.pack(anchor="w", **p)

        ctk.CTkLabel(card, text="Confirm New Password", anchor="w").pack(anchor="w", **p)
        self.confirm_pw = ctk.CTkEntry(card, width=360, show="*")
        self.confirm_pw.pack(anchor="w", **p)

        self._pw_msg = ctk.CTkLabel(card, text="", font=ctk.CTkFont(size=11))
        self._pw_msg.pack(anchor="w", padx=20, pady=(2, 0))

        ctk.CTkButton(card, text="Change Password", width=160,
                      command=self._change_password).pack(
            anchor="w", padx=20, pady=(8, 20))

    def _change_password(self):
        old     = self.old_pw.get()
        new     = self.new_pw.get()
        confirm = self.confirm_pw.get()
        if not all([old, new, confirm]):
            self._pw_msg.configure(text="All fields are required.", text_color="red")
            return
        if new != confirm:
            self._pw_msg.configure(text="Passwords do not match.", text_color="red")
            return
        try:
            auth_ctrl.change_password(self.user_id, old, new)
            self._pw_msg.configure(text="Password changed successfully.",
                                   text_color="#27ae60")
            self.old_pw.delete(0, "end")
            self.new_pw.delete(0, "end")
            self.confirm_pw.delete(0, "end")
        except Exception as e:
            self._pw_msg.configure(text=str(e), text_color="red")

    # ── preferences ──────────────────────────────────────────────

    def _build_preferences(self, parent):
        card = self._card(parent, "App Preferences")
        ctk.CTkLabel(card, text="Appearance Mode", anchor="w").pack(
            anchor="w", padx=20, pady=(0, 6))

        current  = ctk.get_appearance_mode()
        mode_var = ctk.StringVar(value=current)
        ctk.CTkSegmentedButton(
            card, values=["Light", "Dark", "System"],
            variable=mode_var, width=300,
            command=lambda v: ctk.set_appearance_mode(v),
        ).pack(anchor="w", padx=20, pady=(0, 20))

    # ── account ──────────────────────────────────────────────────

    def _build_account(self, parent):
        card = self._card(parent, "Account")
        ctk.CTkButton(
            card, text="Log Out",
            width=160,
            fg_color="transparent",
            border_width=2,
            border_color="#c0392b",
            text_color="#c0392b",
            hover_color="#fadbd8",
            command=self._logout,
        ).pack(anchor="w", padx=20, pady=(0, 20))

    def _logout(self):
        root = self.winfo_toplevel()
        if hasattr(root, "_logout"):
            root._logout()
        else:
            session_mod.SESSION.clear()
            root.destroy()
            from views.login import LoginWindow
            LoginWindow().mainloop()
