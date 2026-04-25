import sys
import traceback
import customtkinter as ctk
from views.login import LoginWindow


def _global_exc_handler(exc_type, exc_value, exc_tb):
    traceback.print_exception(exc_type, exc_value, exc_tb)
    try:
        popup = ctk.CTkToplevel()
        popup.title("Unexpected Error")
        popup.geometry("500x240")
        popup.grab_set()
        ctk.CTkLabel(
            popup,
            text="An unexpected error occurred:",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#c0392b",
        ).pack(pady=(28, 8))
        ctk.CTkLabel(
            popup,
            text=f"{exc_type.__name__}: {exc_value}",
            font=ctk.CTkFont(size=12),
            wraplength=450,
            text_color="#2c3e50",
        ).pack(padx=24)
        ctk.CTkLabel(
            popup,
            text="Full traceback printed to terminal.",
            font=ctk.CTkFont(size=11),
            text_color="gray",
        ).pack(pady=(8, 0))
        ctk.CTkButton(popup, text="Close", width=120,
                      command=popup.destroy).pack(pady=(16, 0))
    except Exception:
        pass


sys.excepthook = _global_exc_handler

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

if __name__ == "__main__":
    app = LoginWindow()
    app.mainloop()
