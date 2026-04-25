import csv
import os
from tkinter import filedialog, messagebox
import customtkinter as ctk


# ── core import ─────────────────────────────────────────────────

def import_csv(required_columns, row_processor):
    """
    Opens a file dialog, reads a CSV, and calls row_processor(row_dict) for
    each valid row.

    required_columns : list[str] — columns that must be present and non-empty
    row_processor    : callable(dict) — raises on bad data, otherwise inserts

    Returns (success_count: int, errors: list[str])
    """
    filepath = filedialog.askopenfilename(
        title="Select CSV file",
        filetypes=[("CSV files", "*.csv")],
    )
    if not filepath:
        return 0, []

    errors  = []
    success = 0

    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, start=2):   # row 1 = header
            missing = [
                c for c in required_columns
                if not row.get(c, "").strip()
            ]
            if missing:
                errors.append(f"Row {i}: missing fields: {', '.join(missing)}")
                continue
            try:
                row_processor(row)
                success += 1
            except Exception as e:
                errors.append(f"Row {i}: {e}")

    return success, errors


# ── result popup ────────────────────────────────────────────────

def show_import_result(parent, success_count, errors_list):
    win = ctk.CTkToplevel(parent)
    win.title("Import Result")
    win.geometry("460x360")
    win.resizable(False, False)
    win.grab_set()

    # success line
    ctk.CTkLabel(
        win,
        text=f"✓  {success_count} row{'s' if success_count != 1 else ''} imported successfully.",
        font=ctk.CTkFont(size=13, weight="bold"),
        text_color="#27ae60",
    ).pack(anchor="w", padx=24, pady=(20, 4))

    if errors_list:
        ctk.CTkLabel(
            win,
            text=f"⚠  {len(errors_list)} row{'s' if len(errors_list) != 1 else ''} skipped:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#e67e22",
        ).pack(anchor="w", padx=24, pady=(6, 4))

        scroll = ctk.CTkScrollableFrame(win, height=200)
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 8))
        for err in errors_list:
            ctk.CTkLabel(scroll, text=err, anchor="w",
                         font=ctk.CTkFont(size=11),
                         text_color="#c0392b").pack(fill="x", pady=1)

    ctk.CTkButton(win, text="Close", width=120,
                  command=win.destroy).pack(pady=(8, 16))


# ── export ──────────────────────────────────────────────────────

def export_to_csv(data_list, filename_prefix):
    if not data_list:
        messagebox.showwarning("Nothing to export", "No data to export.")
        return

    filepath = filedialog.asksaveasfilename(
        title="Save CSV",
        initialfile=f"{filename_prefix}.csv",
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv")],
    )
    if not filepath:
        return

    try:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(data_list[0].keys()))
            writer.writeheader()
            writer.writerows(data_list)
        messagebox.showinfo("Export complete",
                            f"Saved {len(data_list)} rows to:\n{filepath}")
    except Exception as e:
        messagebox.showerror("Export failed", str(e))


# ── template download ────────────────────────────────────────────

def download_template(columns, filename):
    dest = os.path.join(os.path.expanduser("~/Downloads"), filename)
    try:
        with open(dest, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(columns)
        messagebox.showinfo("Template saved",
                            f"Template saved to Downloads/{filename}")
    except Exception as e:
        messagebox.showerror("Error", f"Could not save template:\n{e}")
