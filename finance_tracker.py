import os
import sqlite3
from datetime import datetime
import pandas as pd
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import messagebox
from PIL import Image, ImageTk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ==============================
# BACKEND - DATABASE HANDLING
# ==============================
class FinanceDB:
    def __init__(self, db_name="database.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_table()

    def create_table(self):
        query = """CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT,
                    category TEXT,
                    description TEXT,
                    amount REAL,
                    type TEXT
                )"""
        self.conn.execute(query)
        self.conn.commit()

    def add_transaction(self, date, category, description, amount, t_type):
        query = "INSERT INTO transactions (date, category, description, amount, type) VALUES (?, ?, ?, ?, ?)"
        self.conn.execute(query, (date, category, description, amount, t_type))
        self.conn.commit()

    def fetch_all(self):
        return pd.read_sql_query("SELECT * FROM transactions", self.conn)

    def fetch_monthly(self, month, year):
        query = "SELECT * FROM transactions WHERE strftime('%m', date)=? AND strftime('%Y', date)=?"
        return pd.read_sql_query(query, self.conn, params=(f"{int(month):02d}", str(year)))


# ==============================
# FRONTEND - GUI
# ==============================
class FinanceApp:
    def __init__(self, root):
        self.db = FinanceDB()
        self.root = root
        self.root.title("💸 Personal Finance Tracker")
        self.root.geometry("1000x700")

        self.bg_image_path = "background.jpg"  # <--- your background image
        self._set_background()

        self.categories = ["Food", "Rent", "Utilities", "Entertainment", "Transport", "Savings", "Other"]

        self._build_ui()
        self.load_data()
        self._create_reports_folder()

    def _set_background(self):
        """Sets and resizes the background image dynamically."""
        if not os.path.exists(self.bg_image_path):
            return  # fallback if no image found

        # Load image
        img = Image.open(self.bg_image_path)
        img = img.resize((1000, 700), Image.Resampling.LANCZOS)
        self.bg_img = ImageTk.PhotoImage(img)

        # Create background label
        self.bg_label = ttk.Label(self.root, image=self.bg_img)
        self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)

    def _create_reports_folder(self):
        if not os.path.exists("reports"):
            os.makedirs("reports")

    def _build_ui(self):
        # Title
        self.title_label = ttk.Label(self.root, text="💰 Personal Finance Tracker", font=("Helvetica", 22, "bold"), bootstyle=INVERSE)
        self.title_label.place(relx=0.5, y=30, anchor="center")

        # Frame for Form
        form_frame = ttk.Frame(self.root, padding=10, bootstyle="dark")
        form_frame.place(relx=0.5, rely=0.17, anchor="center")

        ttk.Label(form_frame, text="Date (YYYY-MM-DD):").grid(row=0, column=0, padx=5, pady=5)
        self.date_entry = ttk.Entry(form_frame, width=15)
        self.date_entry.insert(0, datetime.today().strftime("%Y-%m-%d"))
        self.date_entry.grid(row=0, column=1)

        ttk.Label(form_frame, text="Category:").grid(row=0, column=2, padx=5)
        self.category_box = ttk.Combobox(form_frame, values=self.categories, width=15)
        self.category_box.current(0)
        self.category_box.grid(row=0, column=3)

        ttk.Label(form_frame, text="Description:").grid(row=1, column=0, padx=5, pady=5)
        self.desc_entry = ttk.Entry(form_frame, width=30)
        self.desc_entry.grid(row=1, column=1, columnspan=3, sticky="we")

        ttk.Label(form_frame, text="Amount:").grid(row=2, column=0, padx=5, pady=5)
        self.amount_entry = ttk.Entry(form_frame, width=15)
        self.amount_entry.grid(row=2, column=1)

        ttk.Label(form_frame, text="Type:").grid(row=2, column=2)
        self.type_box = ttk.Combobox(form_frame, values=["Expense", "Income"], width=15)
        self.type_box.current(0)
        self.type_box.grid(row=2, column=3)

        ttk.Button(form_frame, text="➕ Add Transaction", bootstyle=SUCCESS, command=self.add_transaction).grid(row=3, column=0, columnspan=4, pady=10)

        # Treeview for Transactions
        self.tree_frame = ttk.Frame(self.root)
        self.tree_frame.place(relx=0.5, rely=0.45, anchor="center")

        self.tree = ttk.Treeview(self.tree_frame, columns=("Date", "Category", "Description", "Amount", "Type"), show="headings", height=10, bootstyle=INFO)
        for col in self.tree["columns"]:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")
        self.tree.pack()

        # Report Frame
        report_frame = ttk.Frame(self.root, padding=10, bootstyle="secondary")
        report_frame.place(relx=0.5, rely=0.74, anchor="center")

        ttk.Label(report_frame, text="Month:").grid(row=0, column=0)
        self.month_entry = ttk.Entry(report_frame, width=5)
        self.month_entry.insert(0, datetime.today().month)
        self.month_entry.grid(row=0, column=1)

        ttk.Label(report_frame, text="Year:").grid(row=0, column=2)
        self.year_entry = ttk.Entry(report_frame, width=8)
        self.year_entry.insert(0, datetime.today().year)
        self.year_entry.grid(row=0, column=3)

        ttk.Button(report_frame, text="📊 Generate Report", bootstyle=PRIMARY, command=self.generate_report).grid(row=0, column=4, padx=10)
        ttk.Button(report_frame, text="🔄 Refresh Data", bootstyle=SECONDARY, command=self.load_data).grid(row=0, column=5, padx=5)

        # Chart Frame
        self.chart_frame = ttk.Frame(self.root, bootstyle="light")
        self.chart_frame.place(relx=0.5, rely=0.9, anchor="center")

    # --------------------------
    # FUNCTIONS
    # --------------------------
    def add_transaction(self):
        date = self.date_entry.get()
        category = self.category_box.get()
        desc = self.desc_entry.get()
        amount = self.amount_entry.get()
        t_type = self.type_box.get()

        if not all([date, category, desc, amount]):
            messagebox.showerror("Error", "All fields are required!")
            return

        try:
            amount = float(amount)
        except ValueError:
            messagebox.showerror("Error", "Amount must be numeric!")
            return

        self.db.add_transaction(date, category, desc, amount, t_type)
        self.load_data()
        messagebox.showinfo("Success", "Transaction added successfully!")
        self.desc_entry.delete(0, 'end')
        self.amount_entry.delete(0, 'end')

    def load_data(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        df = self.db.fetch_all()
        for _, row in df.iterrows():
            self.tree.insert("", "end", values=(row["date"], row["category"], row["description"], row["amount"], row["type"]))

        self.show_charts(df)

    def show_charts(self, df):
        for widget in self.chart_frame.winfo_children():
            widget.destroy()

        if df.empty:
            ttk.Label(self.chart_frame, text="No data available yet.", font=("Arial", 12, "italic")).pack()
            return

        fig = Figure(figsize=(5, 2.5), dpi=100)
        ax = fig.add_subplot(111)

        # Pie chart for expenses
        expense_df = df[df["type"] == "Expense"].groupby("category")["amount"].sum()
        if not expense_df.empty:
            expense_df.plot(kind="pie", autopct="%1.1f%%", startangle=90, ax=ax)
            ax.set_ylabel("")
            ax.set_title("Expense Breakdown by Category")

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack()

    def generate_report(self):
        month = self.month_entry.get()
        year = self.year_entry.get()
        df = self.db.fetch_monthly(month, year)

        if df.empty:
            messagebox.showinfo("No Data", f"No transactions for {month}/{year}")
            return

        total_income = df[df["type"] == "Income"]["amount"].sum()
        total_expense = df[df["type"] == "Expense"]["amount"].sum()
        balance = total_income - total_expense

        report = f"""
📅 Report for {month}/{year}
---------------------------
Total Income: ₹{total_income:.2f}
Total Expense: ₹{total_expense:.2f}
Net Balance: ₹{balance:.2f}
"""
        messagebox.showinfo("Monthly Report", report)

        file_path = f"reports/monthly_report_{month}_{year}.csv"
        df.to_csv(file_path, index=False)
        messagebox.showinfo("Exported", f"Report saved as {file_path}")


# ==============================
# RUN THE APPLICATION
# ==============================
if __name__ == "__main__":
    root = ttk.Window(themename="superhero")  # Try: "darkly", "cosmo", "flatly", "superhero"
    app = FinanceApp(root)
    root.mainloop()
