import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import mysql.connector  # ✅ MySQL Integration


# -----------------------
# Expense Tracker GUI App
# -----------------------
class ExpenseTrackerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Expense Tracker App")
        self.root.geometry("1000x700")
        self.df = pd.DataFrame(columns=["Date", "Category", "Amount", "Note"])

        # MySQL setup
        self.db_config = {
            "host": "localhost",
            "user": "root",        # change if needed
            "password": "root",        # your MySQL password
            "database": "expense_db"
        }
        self.create_db_table()
        self.load_from_mysql()  # load existing data at startup

        self.create_widgets()
        self.update_summary()

    # ---------- MySQL Setup ----------
    def create_db_table(self):
        """Ensure table exists."""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS expenses (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    date DATE NOT NULL,
                    category VARCHAR(100),
                    amount DECIMAL(10,2) NOT NULL,
                    note TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()
        except Exception as e:
            messagebox.showerror("DB Error", f"Error creating table:\n{e}")
        finally:
            if conn.is_connected():
                cur.close()
                conn.close()

    def save_to_mysql(self, date, category, amount, note):
        """Insert new expense into MySQL."""
        try:
            conn = mysql.connector.connect(**self.db_config)
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO expenses (date, category, amount, note) VALUES (%s, %s, %s, %s)",
                (date, category, amount, note)
            )
            conn.commit()
        except Exception as e:
            messagebox.showerror("DB Error", f"Error saving to MySQL:\n{e}")
        finally:
            if conn.is_connected():
                cur.close()
                conn.close()

    def load_from_mysql(self):
        """Load all data from MySQL into DataFrame."""
        try:
            conn = mysql.connector.connect(**self.db_config)
            df = pd.read_sql("SELECT date AS Date, category AS Category, amount AS Amount, note AS Note FROM expenses", conn)
            df["Amount"] = df["Amount"].astype(float)
            self.df = df
        except Exception as e:
            messagebox.showwarning("DB Load", f"No data loaded from MySQL:\n{e}")
        finally:
            if conn.is_connected():
                conn.close()

    # ---------- GUI ----------
    def create_widgets(self):
        frm_top = ttk.LabelFrame(self.root, text="Add New Expense", padding=10)
        frm_top.pack(fill="x", padx=10, pady=6)

        ttk.Label(frm_top, text="Date (YYYY-MM-DD):").grid(row=0, column=0, sticky="w")
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        ttk.Entry(frm_top, textvariable=self.date_var, width=15).grid(row=0, column=1, padx=6)

        ttk.Label(frm_top, text="Category:").grid(row=0, column=2, sticky="w")
        self.cat_var = tk.StringVar()
        ttk.Combobox(frm_top, textvariable=self.cat_var, values=["Food", "Travel", "Shopping", "Bills", "Other"], width=18).grid(row=0, column=3, padx=6)

        ttk.Label(frm_top, text="Amount:").grid(row=0, column=4, sticky="w")
        self.amount_var = tk.StringVar()
        ttk.Entry(frm_top, textvariable=self.amount_var, width=12).grid(row=0, column=5, padx=6)

        ttk.Label(frm_top, text="Note:").grid(row=1, column=0, sticky="w", pady=6)
        self.note_var = tk.StringVar()
        ttk.Entry(frm_top, textvariable=self.note_var, width=50).grid(row=1, column=1, columnspan=3, sticky="w", padx=6)

        ttk.Button(frm_top, text="Add Expense", command=self.add_expense).grid(row=1, column=4, padx=6)
        ttk.Button(frm_top, text="Reload from MySQL", command=self.reload_mysql).grid(row=1, column=5, padx=6)

        # Table + summary (same as your version)
        frm_mid = ttk.LabelFrame(self.root, text="Expenses", padding=10)
        frm_mid.pack(fill="both", expand=True, padx=10, pady=6)

        cols = ("Date", "Category", "Amount", "Note")
        self.tree = ttk.Treeview(frm_mid, columns=cols, show="headings")
        for c in cols:
            self.tree.heading(c, text=c)
            self.tree.column(c, width=120 if c != "Note" else 300)
        self.tree.pack(fill="both", expand=True)

        frm_right = ttk.LabelFrame(self.root, text="Summary & Chart", padding=10)
        frm_right.pack(fill="both", padx=10, pady=6)
        self.total_label = ttk.Label(frm_right, text="Total: $0.00", font=("TkDefaultFont", 12, "bold"))
        self.total_label.pack(anchor="w", pady=4)

    # ---------- Add Expense ----------
    def add_expense(self):
        date = self.date_var.get().strip()
        category = self.cat_var.get().strip() or "Other"
        note = self.note_var.get().strip()
        amt_text = self.amount_var.get().strip()

        try:
            datetime.strptime(date, "%Y-%m-%d")
        except Exception:
            messagebox.showerror("Invalid Date", "Date must be YYYY-MM-DD")
            return

        try:
            amount = float(amt_text)
            if amount <= 0:
                raise ValueError
        except Exception:
            messagebox.showerror("Invalid Amount", "Enter a positive number.")
            return

        # Add to DataFrame and MySQL
        new_row = {"Date": date, "Category": category, "Amount": amount, "Note": note}
        self.df = pd.concat([self.df, pd.DataFrame([new_row])], ignore_index=True)
        self.save_to_mysql(date, category, amount, note)  # ✅ save to MySQL

        self.refresh_table(self.df)
        self.update_summary()
        self.amount_var.set("")
        self.note_var.set("")

    def reload_mysql(self):
        """Reload data from database."""
        self.load_from_mysql()
        self.refresh_table(self.df)
        self.update_summary()

    def refresh_table(self, df):
        for r in self.tree.get_children():
            self.tree.delete(r)
        for _, row in df.iterrows():
            self.tree.insert("", "end", values=(row["Date"], row["Category"], f"{row['Amount']:.2f}", row["Note"]))

    def update_summary(self, df=None):
        if df is None:
            df = self.df
        total = df["Amount"].sum() if not df.empty else 0.0
        self.total_label.config(text=f"Total: ${total:.2f}")


# -------------------------
# Run the application
# -------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ExpenseTrackerApp(root)
    root.mainloop()
