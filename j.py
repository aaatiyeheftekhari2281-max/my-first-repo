import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime, timedelta
import webbrowser
import os

# ================= پایگاه داده =================
class Database:
    def __init__(self):
        self.conn = sqlite3.connect('golban_db.sqlite')
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS plants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                stock INTEGER NOT NULL,
                purchase_price REAL NOT NULL,
                sale_price REAL NOT NULL,
                low_stock_threshold INTEGER DEFAULT 5
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                total_price REAL NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                plant_id INTEGER,
                quantity INTEGER,
                price REAL,
                FOREIGN KEY(order_id) REFERENCES orders(id),
                FOREIGN KEY(plant_id) REFERENCES plants(id)
            )
        ''')
        self.conn.commit()


# ================= اپلیکیشن =================
class GolbanApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("گلبان - مدیریت گلخانه")
        self.geometry("1100x700")
        self.configure(bg="#f1f8e9")

        self.db = Database()

        self.font_title = ("Tahoma", 12, "bold")
        self.font_normal = ("Tahoma", 10)

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure(".", font=self.font_normal)
        self.style.configure("TNotebook.Tab", font=("Tahoma", 10, "bold"), padding=[10, 6])
        self.style.configure("Treeview.Heading", font=("Tahoma", 10, "bold"), background="#81c784")

        self.create_widgets()

    def create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_inventory = ttk.Frame(self.notebook)
        self.tab_orders = ttk.Frame(self.notebook)
        self.tab_reports = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_inventory, text="مدیریت موجودی")
        self.notebook.add(self.tab_orders, text="مدیریت سفارشات")
        self.notebook.add(self.tab_reports, text="گزارش‌گیری")

        self.setup_inventory_tab()
        self.setup_orders_tab()
        self.setup_reports_tab()

    # ================= 1) موجودی =================
    def setup_inventory_tab(self):
        form_frame = tk.LabelFrame(self.tab_inventory, text="مشخصات گیاه", font=self.font_title, bg="#f1f8e9")
        form_frame.pack(side="right", fill="y", padx=10, pady=10)

        labels = ["نام گیاه:", "موجودی:", "قیمت خرید:", "قیمت فروش:", "حد هشدار:"]
        self.entries = {}
        for i, text in enumerate(labels):
            tk.Label(form_frame, text=text, font=self.font_normal, bg="#f1f8e9").grid(row=i, column=1, sticky="e", padx=5, pady=6)
            entry = ttk.Entry(form_frame, justify="right")
            entry.grid(row=i, column=0, padx=5, pady=6)
            self.entries[text] = entry

        btn_frame = tk.Frame(form_frame, bg="#f1f8e9")
        btn_frame.grid(row=len(labels), column=0, columnspan=2, pady=12)

        ttk.Button(btn_frame, text="افزودن گیاه", command=self.add_plant).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="ویرایش گیاه", command=self.edit_plant).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="حذف گیاه", command=self.delete_plant).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="پاک کردن فرم", command=self.clear_inventory_form).pack(fill="x", pady=2)

        table_frame = tk.Frame(self.tab_inventory, bg="#f1f8e9")
        table_frame.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        self.tree_inventory = ttk.Treeview(
            table_frame,
            columns=("id", "name", "stock", "p_price", "s_price", "threshold"),
            show="headings"
        )
        self.tree_inventory.heading("id", text="ID")
        self.tree_inventory.heading("name", text="نام گیاه")
        self.tree_inventory.heading("stock", text="موجودی")
        self.tree_inventory.heading("p_price", text="خرید")
        self.tree_inventory.heading("s_price", text="فروش")
        self.tree_inventory.heading("threshold", text="حد هشدار")

        self.tree_inventory.column("id", width=50, anchor="center")
        self.tree_inventory.column("name", width=200, anchor="center")
        self.tree_inventory.column("stock", width=80, anchor="center")
        self.tree_inventory.column("p_price", width=120, anchor="center")
        self.tree_inventory.column("s_price", width=120, anchor="center")
        self.tree_inventory.column("threshold", width=90, anchor="center")

        self.tree_inventory.tag_configure("low_stock", background="#ffebee", foreground="#c62828")

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_inventory.yview)
        self.tree_inventory.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree_inventory.pack(fill="both", expand=True)

        self.tree_inventory.bind("<<TreeviewSelect>>", self.on_plant_select)
        self.refresh_inventory_table()

    def refresh_inventory_table(self):
        for item in self.tree_inventory.get_children():
            self.tree_inventory.delete(item)

        self.db.cursor.execute("SELECT * FROM plants ORDER BY id DESC")
        for row in self.db.cursor.fetchall():
            tags = ("low_stock",) if row[2] <= row[5] else ()
            self.tree_inventory.insert("", "end", values=row, tags=tags)

        if hasattr(self, "combo_plants"):
            self.refresh_plants_combo()

    def on_plant_select(self, event):
        selected = self.tree_inventory.selection()
        if not selected:
            return
        values = self.tree_inventory.item(selected[0], "values")
        self.clear_inventory_form()
        keys = ["نام گیاه:", "موجودی:", "قیمت خرید:", "قیمت فروش:", "حد هشدار:"]
        for i, val in enumerate(values[1:]):
            self.entries[keys[i]].insert(0, str(val))

    def clear_inventory_form(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)

    def add_plant(self):
        try:
            name = self.entries["نام گیاه:"].get().strip()
            stock = int(self.entries["موجودی:"].get())
            p = float(self.entries["قیمت خرید:"].get())
            s = float(self.entries["قیمت فروش:"].get())
            th = int(self.entries["حد هشدار:"].get())

            if not name:
                raise ValueError("نام گیاه خالی است")

            self.db.cursor.execute(
                "INSERT INTO plants (name, stock, purchase_price, sale_price, low_stock_threshold) VALUES (?, ?, ?, ?, ?)",
                (name, stock, p, s, th)
            )
            self.db.conn.commit()
            self.refresh_inventory_table()
            self.clear_inventory_form()
            messagebox.showinfo("موفقیت", "گیاه با موفقیت اضافه شد.")
        except Exception as e:
            messagebox.showerror("خطا", f"ورودی نامعتبر است.\n{e}")

    def edit_plant(self):
        selected = self.tree_inventory.selection()
        if not selected:
            messagebox.showwarning("هشدار", "یک گیاه انتخاب کنید.")
            return

        plant_id = self.tree_inventory.item(selected[0], "values")[0]

        try:
            name = self.entries["نام گیاه:"].get().strip()
            stock = int(self.entries["موجودی:"].get())
            p = float(self.entries["قیمت خرید:"].get())
            s = float(self.entries["قیمت فروش:"].get())
            th = int(self.entries["حد هشدار:"].get())

            if not name:
                raise ValueError("نام گیاه خالی است")

            self.db.cursor.execute(
                "UPDATE plants SET name=?, stock=?, purchase_price=?, sale_price=?, low_stock_threshold=? WHERE id=?",
                (name, stock, p, s, th, plant_id)
            )
            self.db.conn.commit()
            self.refresh_inventory_table()
            self.clear_inventory_form()
            messagebox.showinfo("موفقیت", "ویرایش انجام شد.")
        except Exception as e:
            messagebox.showerror("خطا", f"ورودی نامعتبر است.\n{e}")

    def delete_plant(self):
        selected = self.tree_inventory.selection()
        if not selected:
            messagebox.showwarning("هشدار", "یک گیاه انتخاب کنید.")
            return

        plant_id = self.tree_inventory.item(selected[0], "values")[0]

        if not messagebox.askyesno("تایید", "حذف شود؟"):
            return

        try:
            self.db.cursor.execute("DELETE FROM plants WHERE id=?", (plant_id,))
            self.db.conn.commit()
            self.refresh_inventory_table()
            self.clear_inventory_form()
            messagebox.showinfo("موفقیت", "گیاه حذف شد.")
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف گیاه:\n{e}")

    # ================= 2) سفارشات =================
    def setup_orders_tab(self):
        root = tk.Frame(self.tab_orders, bg="#f1f8e9")
        root.pack(fill="both", expand=True, padx=10, pady=10)

        # سمت راست: ثبت سفارش
        right = tk.LabelFrame(root, text="ثبت سفارش جدید", font=self.font_title, bg="#f1f8e9")
        right.pack(side="right", fill="y", padx=10)

        tk.Label(right, text="نام مشتری:", bg="#f1f8e9").pack(anchor="e")
        self.entry_customer = ttk.Entry(right, justify="right")
        self.entry_customer.pack(fill="x", pady=4)

        tk.Label(right, text="انتخاب گیاه:", bg="#f1f8e9").pack(anchor="e")
        self.combo_plants = ttk.Combobox(right, state="readonly", justify="right")
        self.combo_plants.pack(fill="x", pady=4)

        ttk.Button(right, text="بروزرسانی لیست گیاهان", command=self.refresh_plants_combo).pack(fill="x", pady=4)

        tk.Label(right, text="تعداد:", bg="#f1f8e9").pack(anchor="e")
        self.entry_order_qty = ttk.Entry(right, justify="right")
        self.entry_order_qty.pack(fill="x", pady=4)

        ttk.Button(right, text="افزودن به سبد خرید", command=self.add_to_cart).pack(fill="x", pady=6)

        tk.Label(right, text="سبد خرید:", bg="#f1f8e9").pack(anchor="e")
        self.listbox_cart = tk.Listbox(right, height=10)
        self.listbox_cart.pack(fill="both", expand=True, pady=4)

        self.cart_total_var = tk.StringVar(value="جمع سبد: 0 تومان")
        tk.Label(right, textvariable=self.cart_total_var, bg="#f1f8e9", font=self.font_normal).pack(anchor="e", pady=4)

        ttk.Button(right, text="حذف همه آیتم‌های سبد", command=self.clear_cart).pack(fill="x", pady=4)
        ttk.Button(right, text="ثبت نهایی سفارش", command=self.submit_order).pack(fill="x", pady=8)

        # سمت چپ: لیست سفارش‌ها
        left = tk.Frame(root, bg="#f1f8e9")
        left.pack(side="left", fill="both", expand=True)

        stats = tk.Frame(left, bg="#f1f8e9")
        stats.pack(fill="x", pady=5)

        self.count_preparing_var = tk.StringVar(value="درحال آماده‌سازی: 0")
        self.count_delivered_var = tk.StringVar(value="تحویل داده شده: 0")
        tk.Label(stats, textvariable=self.count_preparing_var, bg="#f1f8e9", font=self.font_normal).pack(side="right", padx=10)
        tk.Label(stats, textvariable=self.count_delivered_var, bg="#f1f8e9", font=self.font_normal).pack(side="right", padx=10)

        # سفارش‌های در حال آماده‌سازی
        preparing_frame = tk.LabelFrame(left, text="سفارش‌های در حال آماده‌سازی", font=self.font_title, bg="#f1f8e9")
        preparing_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.tree_preparing = ttk.Treeview(
            preparing_frame,
            columns=("id", "customer", "date", "total"),
            show="headings",
            height=7
        )
        self.tree_preparing.heading("id", text="شماره")
        self.tree_preparing.heading("customer", text="مشتری")
        self.tree_preparing.heading("date", text="تاریخ")
        self.tree_preparing.heading("total", text="مبلغ")

        for c, w in [("id", 70), ("customer", 180), ("date", 140), ("total", 120)]:
            self.tree_preparing.column(c, width=w, anchor="center")

        self.tree_preparing.pack(fill="both", expand=True, padx=5, pady=5)

        btns_prep = tk.Frame(preparing_frame, bg="#f1f8e9")
        btns_prep.pack(fill="x", padx=5, pady=5)
        ttk.Button(btns_prep, text="تغییر وضعیت به تحویل داده شده", command=self.mark_as_delivered).pack(side="right", padx=2)
        ttk.Button(btns_prep, text="چاپ فاکتور", command=self.print_invoice_html_from_preparing).pack(side="right", padx=2)
        ttk.Button(btns_prep, text="حذف سفارش", command=lambda: self.delete_order(self.tree_preparing, "preparing")).pack(side="left", padx=2)

        # سفارش‌های تحویل داده شده
        delivered_frame = tk.LabelFrame(left, text="سفارش‌های تحویل داده شده", font=self.font_title, bg="#f1f8e9")
        delivered_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.tree_delivered = ttk.Treeview(
            delivered_frame,
            columns=("id", "customer", "date", "total"),
            show="headings",
            height=7
        )
        self.tree_delivered.heading("id", text="شماره")
        self.tree_delivered.heading("customer", text="مشتری")
        self.tree_delivered.heading("date", text="تاریخ")
        self.tree_delivered.heading("total", text="مبلغ")

        for c, w in [("id", 70), ("customer", 180), ("date", 140), ("total", 120)]:
            self.tree_delivered.column(c, width=w, anchor="center")

        self.tree_delivered.pack(fill="both", expand=True, padx=5, pady=5)

        btns_deliv = tk.Frame(delivered_frame, bg="#f1f8e9")
        btns_deliv.pack(fill="x", padx=5, pady=5)
        ttk.Button(btns_deliv, text="حذف از تاریخچه", command=lambda: self.delete_order(self.tree_delivered, "delivered")).pack(side="left", padx=2)

        self.cart = []
        self.refresh_plants_combo()
        self.refresh_orders_lists()

    def refresh_plants_combo(self):
        self.db.cursor.execute("SELECT id, name, sale_price, stock FROM plants ORDER BY name")
        self.order_plants_list = self.db.cursor.fetchall()
        self.combo_plants["values"] = [
            f"{pid} - {name} | موجودی:{stock} | قیمت:{sale_price:,.0f}"
            for pid, name, sale_price, stock in self.order_plants_list
        ]
        if self.combo_plants["values"]:
            self.combo_plants.current(0)
        else:
            self.combo_plants.set("")

    def refresh_orders_lists(self):
        for t in (self.tree_preparing, self.tree_delivered):
            for item in t.get_children():
                t.delete(item)

        self.db.cursor.execute(
            "SELECT id, customer_name, order_date, total_price FROM orders WHERE status='Preparing' ORDER BY id DESC"
        )
        preparing = self.db.cursor.fetchall()
        for row in preparing:
            self.tree_preparing.insert("", "end", values=row)

        self.db.cursor.execute(
            "SELECT id, customer_name, order_date, total_price FROM orders WHERE status='Delivered' ORDER BY id DESC"
        )
        delivered = self.db.cursor.fetchall()
        for row in delivered:
            self.tree_delivered.insert("", "end", values=row)

        self.count_preparing_var.set(f"درحال آماده‌سازی: {len(preparing)}")
        self.count_delivered_var.set(f"تحویل داده شده: {len(delivered)}")

    def add_to_cart(self):
        if not self.combo_plants["values"]:
            messagebox.showwarning("هشدار", "هیچ گیاهی ثبت نشده است. ابتدا از تب موجودی گیاه اضافه کنید.")
            return

        idx = self.combo_plants.current()
        if idx < 0:
            messagebox.showwarning("هشدار", "لطفاً یک گیاه انتخاب کنید.")
            return

        try:
            qty = int(self.entry_order_qty.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("خطا", "تعداد باید یک عدد صحیح مثبت باشد.")
            return

        plant_id, name, sale_price, stock = self.order_plants_list[idx]

        in_cart_qty = sum(item["qty"] for item in self.cart if item["plant_id"] == plant_id)
        if stock < (in_cart_qty + qty):
            messagebox.showerror("خطا", f"موجودی کافی نیست. موجودی فعلی: {stock}")
            return

        self.cart.append({
            "plant_id": plant_id,
            "name": name,
            "qty": qty,
            "price": sale_price
        })

        self.listbox_cart.insert(tk.END, f"{name} | {qty} عدد | {qty * sale_price:,.0f} تومان")
        self.entry_order_qty.delete(0, tk.END)
        self.update_cart_total()

    def update_cart_total(self):
        total = sum(item["qty"] * item["price"] for item in self.cart)
        self.cart_total_var.set(f"جمع سبد: {total:,.0f} تومان")

    def clear_cart(self):
        self.cart.clear()
        self.listbox_cart.delete(0, tk.END)
        self.update_cart_total()

    def submit_order(self):
        customer = self.entry_customer.get().strip()
        if not customer:
            messagebox.showwarning("هشدار", "نام مشتری را وارد کنید.")
            return

        if not self.cart:
            messagebox.showwarning("هشدار", "سبد خرید خالی است.")
            return

        total = sum(item["qty"] * item["price"] for item in self.cart)
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M")

        self.db.cursor.execute(
            "INSERT INTO orders (customer_name, order_date, status, total_price) VALUES (?, ?, 'Preparing', ?)",
            (customer, date_str, total)
        )
        order_id = self.db.cursor.lastrowid

        for item in self.cart:
            self.db.cursor.execute(
                "INSERT INTO order_items (order_id, plant_id, quantity, price) VALUES (?, ?, ?, ?)",
                (order_id, item["plant_id"], item["qty"], item["price"])
            )
            self.db.cursor.execute(
                "UPDATE plants SET stock = stock - ? WHERE id = ?",
                (item["qty"], item["plant_id"])
            )

        self.db.conn.commit()

        messagebox.showinfo("موفقیت", f"سفارش شماره {order_id} ثبت شد.")
        self.clear_cart()
        self.entry_customer.delete(0, tk.END)
        self.refresh_inventory_table()
        self.refresh_plants_combo()
        self.refresh_orders_lists()

    def get_selected_preparing_order_id(self):
        sel = self.tree_preparing.selection()
        if not sel:
            return None
        return int(self.tree_preparing.item(sel[0], "values")[0])

    def mark_as_delivered(self):
        order_id = self.get_selected_preparing_order_id()
        if order_id is None:
            messagebox.showwarning("هشدار", "یک سفارش از لیست «در حال آماده‌سازی» انتخاب کنید.")
            return

        self.db.cursor.execute("UPDATE orders SET status='Delivered' WHERE id=?", (order_id,))
        self.db.conn.commit()
        self.refresh_orders_lists()
        messagebox.showinfo("موفقیت", "وضعیت سفارش به «تحویل داده شده» تغییر کرد.")

    def delete_order(self, tree, order_type):
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("هشدار", "لطفاً یک سفارش را انتخاب کنید.")
            return

        order_id = tree.item(selected[0], "values")[0]

        if order_type == "preparing":
            confirm_text = f"آیا از حذف سفارش شماره {order_id} از لیست در حال آماده‌سازی مطمئن هستید؟"
        else:
            confirm_text = f"آیا از حذف سفارش شماره {order_id} از تاریخچه مطمئن هستید؟"

        if not messagebox.askyesno("تایید حذف", confirm_text):
            return

        try:
            self.db.cursor.execute("DELETE FROM order_items WHERE order_id=?", (order_id,))
            self.db.cursor.execute("DELETE FROM orders WHERE id=?", (order_id,))
            self.db.conn.commit()
            self.refresh_orders_lists()
            messagebox.showinfo("موفقیت", "سفارش با موفقیت حذف شد.")
        except Exception as e:
            messagebox.showerror("خطا", f"خطا در حذف سفارش:\n{e}")

    def print_invoice_html_from_preparing(self):
        order_id = self.get_selected_preparing_order_id()
        if order_id is None:
            messagebox.showwarning("هشدار", "برای چاپ فاکتور، یک سفارش انتخاب کنید.")
            return
        self.print_invoice_html(order_id)

    def print_invoice_html(self, order_id: int):
        self.db.cursor.execute(
            "SELECT id, customer_name, order_date, status, total_price FROM orders WHERE id=?",
            (order_id,)
        )
        order = self.db.cursor.fetchone()
        if not order:
            messagebox.showerror("خطا", "سفارش پیدا نشد.")
            return

        self.db.cursor.execute("""
            SELECT plants.name, order_items.quantity, order_items.price
            FROM order_items
            JOIN plants ON plants.id = order_items.plant_id
            WHERE order_items.order_id=?
        """, (order_id,))
        items = self.db.cursor.fetchall()

        html = f"""
<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<title>فاکتور گلبان</title>
<style>
body{{font-family:Tahoma,Arial; padding:20px;}}
.box{{max-width:700px;margin:auto;border:1px solid #ccc;padding:20px;}}
h2{{margin:0 0 10px 0;}}
table{{width:100%;border-collapse:collapse;margin-top:10px;}}
th,td{{border:1px solid #ddd;padding:8px;text-align:center;}}
th{{background:#e8f5e9;}}
.total{{font-weight:bold;}}
button{{padding:8px 16px;font-family:Tahoma;}}
</style>
</head>
<body>
<div class="box">
  <h2>فاکتور گلخانه گلبان</h2>
  <div>شماره سفارش: {order[0]}</div>
  <div>مشتری: {order[1]}</div>
  <div>تاریخ: {order[2]}</div>
  <hr>
  <table>
    <tr><th>نام گیاه</th><th>تعداد</th><th>قیمت واحد</th><th>جمع</th></tr>
"""
        for name, qty, price in items:
            html += f"<tr><td>{name}</td><td>{qty}</td><td>{price:,.0f}</td><td>{qty * price:,.0f}</td></tr>"

        html += f"""
    <tr class="total"><td colspan="3">جمع کل</td><td>{order[4]:,.0f} تومان</td></tr>
  </table>
  <p style="margin-top:15px;">
    <button onclick="window.print()">چاپ</button>
  </p>
</div>
</body>
</html>
"""
        filename = f"invoice_{order_id}.html"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(html)

        webbrowser.open("file://" + os.path.realpath(filename))

    # ================= 3) گزارش‌گیری =================
    def setup_reports_tab(self):
        self.report_label = tk.Label(self.tab_reports, text="آمار فروش", font=self.font_title, bg="#f1f8e9")
        self.report_label.pack(pady=20)
        ttk.Button(self.tab_reports, text="بروزرسانی", command=self.calculate_reports).pack()
        self.calculate_reports()

    def calculate_reports(self):
        now = datetime.now()
        today = now.strftime("%Y-%m-%d")
        seven_days_ago = (now - timedelta(days=7)).strftime("%Y-%m-%d")
        month_ago = (now - timedelta(days=30)).strftime("%Y-%m-%d")

        self.db.cursor.execute("SELECT SUM(total_price) FROM orders WHERE order_date LIKE ?", (f"{today}%",))
        d = self.db.cursor.fetchone()[0] or 0

        self.db.cursor.execute("SELECT SUM(total_price) FROM orders WHERE order_date >= ?", (seven_days_ago,))
        w = self.db.cursor.fetchone()[0] or 0

        self.db.cursor.execute("SELECT SUM(total_price) FROM orders WHERE order_date >= ?", (month_ago,))
        m = self.db.cursor.fetchone()[0] or 0

        self.report_label.config(
            text=f"فروش امروز: {d:,.0f} | ۷ روز: {w:,.0f} | ۳۰ روز: {m:,.0f} تومان"
        )


if __name__ == "__main__":
    app = GolbanApp()
    app.mainloop()
