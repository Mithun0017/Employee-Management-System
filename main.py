import csv
import json
import re
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from sqlcipher3 import dbapi2 as sqlite
from db import Database, DatabaseError


DATABASE_FILE = str(Path(__file__).resolve().with_name("Employee.db"))
db = None

root = tk.Tk()
root.title("Administrator Login")
root.geometry("420x320")
root.minsize(360, 260)
root.configure(bg="#2c3e50")


def clear_window():
    for widget in root.winfo_children():
        widget.destroy()


def build_app():
    clear_window()
    root.title("Employee Management System")
    root.geometry("1200x780")
    root.minsize(650, 520)

    name = tk.StringVar()
    age = tk.StringVar()
    doj = tk.StringVar()
    email = tk.StringVar()
    gender = tk.StringVar()
    contact = tk.StringVar()
    department = tk.StringVar()
    job_title = tk.StringVar()
    status = tk.StringVar(value="Active")
    search_text = tk.StringVar()

    entries_frame = tk.Frame(root, bg="#535c68", padx=12, pady=10)
    entries_frame.pack(fill=tk.X)

    tk.Label(
        entries_frame,
        text="Employee Management System",
        font=("Calibri", 18, "bold"),
        bg="#535c68",
        fg="white",
    ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

    form = tk.Frame(entries_frame, bg="#535c68")
    form.grid(row=1, column=0, columnspan=4, sticky="ew")
    entries_frame.grid_columnconfigure(0, weight=1)

    fields = [
        ("Name", tk.Entry(form, textvariable=name, font=("Calibri", 13))),
        ("Age", tk.Entry(form, textvariable=age, font=("Calibri", 13))),
        (
            "D.O.J (YYYY-MM-DD)",
            tk.Entry(form, textvariable=doj, font=("Calibri", 13)),
        ),
        ("Email", tk.Entry(form, textvariable=email, font=("Calibri", 13))),
        (
            "Gender",
            ttk.Combobox(
                form,
                textvariable=gender,
                values=("Male", "Female", "Other"),
                state="readonly",
                font=("Calibri", 13),
            ),
        ),
        ("Contact", tk.Entry(form, textvariable=contact, font=("Calibri", 13))),
        (
            "Department",
            tk.Entry(form, textvariable=department, font=("Calibri", 13)),
        ),
        ("Job Title", tk.Entry(form, textvariable=job_title, font=("Calibri", 13))),
        (
            "Status",
            ttk.Combobox(
                form,
                textvariable=status,
                values=("Active", "On Leave", "Former"),
                state="readonly",
                font=("Calibri", 13),
            ),
        ),
    ]

    field_labels = [
        tk.Label(
            form,
            text=label,
            bg="#535c68",
            fg="white",
            font=("Calibri", 11),
        )
        for label, _ in fields
    ]

    address_label = tk.Label(
        form,
        text="Address",
        bg="#535c68",
        fg="white",
        font=("Calibri", 11),
    )
    address = tk.Text(form, height=2, font=("Calibri", 13))

    dashboard = tk.Label(
        root,
        bg="#ecf0f1",
        anchor="w",
        padx=12,
        pady=8,
        font=("Calibri", 12, "bold"),
    )
    dashboard.pack(fill=tk.X)

    button_frame = tk.Frame(entries_frame, bg="#535c68")
    button_frame.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(8, 0))

    search_frame = tk.Frame(root, bg="#ecf0f1", padx=10, pady=6)
    search_frame.pack(fill=tk.X)

    tk.Label(search_frame, text="Search:", bg="#ecf0f1").pack(side=tk.LEFT)
    tk.Entry(search_frame, textvariable=search_text).pack(
        side=tk.LEFT,
        fill=tk.X,
        expand=True,
        padx=6,
    )

    tree_frame = tk.Frame(root)
    tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

    columns = (
        "id", "name", "age", "doj", "email", "gender", "contact",
        "department", "job_title", "status", "address",
    )
    headings = (
        "ID", "Name", "Age", "D.O.J", "Email", "Gender", "Contact",
        "Department", "Job Title", "Status", "Address",
    )
    widths = (50, 120, 55, 100, 160, 75, 110, 110, 120, 85, 180)

    style = ttk.Style()
    style.configure("Employee.Treeview", font=("Calibri", 10), rowheight=26)
    style.configure(
        "Employee.Treeview.Heading",
        font=("Calibri", 10, "bold"),
    )

    tree = ttk.Treeview(
        tree_frame,
        columns=columns,
        show="headings",
        style="Employee.Treeview",
    )

    sort_reverse = {column: False for column in columns}

    def sort_by(column):
        items = [
            (tree.set(item, column), item)
            for item in tree.get_children("")
        ]
        numeric_column = column in ("id", "age")

        def sort_key(pair):
            value = pair[0]
            if numeric_column:
                try:
                    return int(value)
                except (TypeError, ValueError):
                    return -1
            return str(value).casefold()

        items.sort(key=sort_key, reverse=sort_reverse[column])
        sort_reverse[column] = not sort_reverse[column]

        for index, (_, item) in enumerate(items):
            tree.move(item, "", index)

    for column, heading, width in zip(columns, headings, widths):
        tree.heading(
            column,
            text=heading,
            command=lambda selected_column=column: sort_by(selected_column),
        )
        tree.column(
            column,
            width=width,
            minwidth=55,
            stretch=True,
            anchor="w",
        )

    y_scrollbar = ttk.Scrollbar(
        tree_frame,
        orient="vertical",
        command=tree.yview,
    )
    x_scrollbar = ttk.Scrollbar(
        tree_frame,
        orient="horizontal",
        command=tree.xview,
    )
    tree.configure(
        yscrollcommand=y_scrollbar.set,
        xscrollcommand=x_scrollbar.set,
    )
    y_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    x_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

    def refresh():
        query = search_text.get().strip().casefold()
        tree.delete(*tree.get_children())

        for row in db.fetch():
            # The database stores address before department.
            display_row = (
                row[0], row[1], row[2], row[3], row[4], row[5], row[6],
                row[8], row[9], row[10], row[7],
            )
            if not query or any(
                query in str(value).casefold() for value in display_row
            ):
                tree.insert("", tk.END, values=display_row)

        total, by_status, department_count = db.dashboard()
        dashboard.config(
            text=(
                f"Employees: {total}    "
                f"Active: {by_status.get('Active', 0)}    "
                f"On leave: {by_status.get('On Leave', 0)}    "
                f"Former: {by_status.get('Former', 0)}    "
                f"Departments: {department_count}"
            )
        )

    def select_employee(event=None):
        selected = tree.focus()
        if not selected:
            return

        row = tree.item(selected)["values"]
        form_variables = (
            name, age, doj, email, gender, contact,
            department, job_title, status,
        )
        form_values = (
            row[1], row[2], row[3], row[4], row[5], row[6],
            row[7], row[8], row[9],
        )

        for variable, value in zip(form_variables, form_values):
            variable.set(value)

        address.delete("1.0", tk.END)
        address.insert(tk.END, row[10])

    def clear_form():
        for variable in (
            name, age, doj, email, gender, contact,
            department, job_title,
        ):
            variable.set("")

        status.set("Active")
        address.delete("1.0", tk.END)
        tree.selection_remove(tree.selection())
        tree.focus("")

    def get_form_values():
        # UI order: name, age, doj, email, gender, contact, department,
        # job title, status, address.
        values = [
            name.get().strip(),
            age.get().strip(),
            doj.get().strip(),
            email.get().strip(),
            gender.get().strip(),
            contact.get().strip(),
            department.get().strip(),
            job_title.get().strip(),
            status.get().strip(),
            address.get("1.0", "end-1c").strip(),
        ]

        if not all(values):
            messagebox.showerror("Input Error", "Please fill in all fields.")
            return None

        try:
            employee_age = int(values[1])
            if not 1 <= employee_age <= 120:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Input Error",
                "Age must be a number between 1 and 120.",
            )
            return None

        try:
            datetime.strptime(values[2], "%Y-%m-%d")
        except ValueError:
            messagebox.showerror(
                "Input Error",
                "Date of joining must use the YYYY-MM-DD format.",
            )
            return None

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", values[3]):
            messagebox.showerror(
                "Input Error",
                "Enter a valid email address.",
            )
            return None

        digits = re.sub(r"\D", "", values[5])
        if (
            not re.fullmatch(r"[+()\-\d\s]+", values[5])
            or not 7 <= len(digits) <= 15
        ):
            messagebox.showerror(
                "Input Error",
                "Enter a valid contact number.",
            )
            return None

        # Database order: name, age, doj, email, gender, contact, address,
        # department, job title, status.
        return values[:6] + [
            values[9], values[6], values[7], values[8]
        ]

    def add_employee():
        values = get_form_values()
        if values is None:
            return

        duplicate = db.duplicate_exists(values[3], values[5])
        if duplicate:
            messagebox.showerror(
                "Duplicate",
                f"That {duplicate} is already assigned to an employee.",
            )
            return

        db.insert(values)
        clear_form()
        refresh()
        messagebox.showinfo("Success", "Employee record added.")

    def update_employee():
        selected = tree.focus()
        if not selected:
            messagebox.showerror(
                "Selection Required",
                "Select an employee to update.",
            )
            return

        values = get_form_values()
        if values is None:
            return

        employee_id = tree.item(selected)["values"][0]
        duplicate = db.duplicate_exists(
            values[3],
            values[5],
            employee_id,
        )
        if duplicate:
            messagebox.showerror(
                "Duplicate",
                f"That {duplicate} is already assigned to another employee.",
            )
            return

        db.update(employee_id, values)
        clear_form()
        refresh()
        messagebox.showinfo("Success", "Employee record updated.")

    def delete_employee():
        selected = tree.focus()
        if not selected:
            messagebox.showerror(
                "Selection Required",
                "Select an employee to delete.",
            )
            return

        row = tree.item(selected)["values"]
        if messagebox.askyesno(
            "Confirm Deletion",
            f"Delete the record for {row[1]}?",
        ):
            db.remove(row[0])
            clear_form()
            refresh()

    def export_csv():
        rows = [tree.item(item)["values"] for item in tree.get_children()]
        if not rows:
            messagebox.showinfo("Export", "There are no records to export.")
            return

        destination = filedialog.asksaveasfilename(
            title="Export employee records",
            defaultextension=".csv",
            initialfile="employees.csv",
            filetypes=[("CSV files", "*.csv")],
        )
        if not destination:
            return

        try:
            with open(
                destination,
                "w",
                newline="",
                encoding="utf-8-sig",
            ) as file:
                writer = csv.writer(file)
                writer.writerow(headings)
                writer.writerows(rows)
        except OSError as error:
            messagebox.showerror("Export Failed", str(error))
            return

        messagebox.showinfo("Export", "CSV export completed.")

    def backup_database():
        destination = filedialog.asksaveasfilename(
            title="Back up employee database",
            defaultextension=".db",
            initialfile="Employee_backup.db",
            filetypes=[("SQLite database", "*.db")],
        )
        if not destination:
            return

        try:
            db.backup(destination)
        except (DatabaseError, OSError, ValueError, sqlite.DatabaseError) as error:
            messagebox.showerror("Backup Failed", str(error))
            return

        messagebox.showinfo("Backup", "Encrypted database backup completed.")

    def restore_database():
        source = filedialog.askopenfilename(
            title="Restore employee database",
            filetypes=[
                ("SQLite database", "*.db"),
                ("All files", "*.*"),
            ],
        )
        if not source:
            return

        if Path(source).resolve() == Path(DATABASE_FILE).resolve():
            messagebox.showerror(
                "Restore Error",
                "Select a backup file, not the active database.",
            )
            return

        if not messagebox.askyesno(
            "Confirm Restore",
            "Replace the current database with this backup?",
        ):
            return

        backup_password = simpledialog.askstring(
            "Backup Password",
            "Enter the admin password that was in use when this backup was created:",
            show="*",
        )
        if backup_password is None:
            return

        try:
            db.restore(source, backup_password)
        except (
            DatabaseError,
            OSError,
            ValueError,
            sqlite.DatabaseError,
        ) as error:
            messagebox.showerror("Restore Failed", str(error))
            return

        clear_form()
        refresh()
        messagebox.showinfo(
            "Restore",
            "Database restored. Your current admin password is unchanged.",
        )

    def show_history():
        selected = tree.focus()
        if not selected:
            messagebox.showerror(
                "Selection Required",
                "Select an employee to view their history.",
            )
            return

        employee_row = tree.item(selected)["values"]
        employee_id = employee_row[0]
        records = db.history(employee_id)

        history_window = tk.Toplevel(root)
        history_window.title("Employee Change History")
        history_window.resizable(True, True)

        screen_width = history_window.winfo_screenwidth()
        screen_height = history_window.winfo_screenheight()
        window_width = min(900, int(screen_width * 0.85))
        window_height = min(650, int(screen_height * 0.85))
        x = (screen_width - window_width) // 2
        y = (screen_height - window_height) // 2
        history_window.geometry(
            f"{window_width}x{window_height}+{x}+{y}"
        )
        history_window.minsize(
            min(500, screen_width),
            min(350, screen_height),
        )

        history_window.grid_rowconfigure(1, weight=1)
        history_window.grid_columnconfigure(0, weight=1)

        tk.Label(
            history_window,
            text=f"Change history for {employee_row[1]}",
            font=("Calibri", 13, "bold"),
            anchor="w",
            padx=10,
            pady=8,
        ).grid(row=0, column=0, sticky="ew")

        content = ttk.Panedwindow(
            history_window,
            orient=tk.VERTICAL,
        )
        content.grid(
            row=1,
            column=0,
            sticky="nsew",
            padx=8,
            pady=(0, 8),
        )

        list_frame = ttk.Frame(content)
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        history_tree = ttk.Treeview(
            list_frame,
            columns=("changed_at", "action"),
            show="headings",
            height=8,
        )
        history_tree.heading("changed_at", text="Changed At")
        history_tree.heading("action", text="Action")
        history_tree.column(
            "changed_at",
            width=170,
            minwidth=130,
            stretch=True,
        )
        history_tree.column(
            "action",
            width=100,
            minwidth=80,
            stretch=False,
        )

        list_scrollbar = ttk.Scrollbar(
            list_frame,
            orient="vertical",
            command=history_tree.yview,
        )
        history_tree.configure(yscrollcommand=list_scrollbar.set)
        history_tree.grid(row=0, column=0, sticky="nsew")
        list_scrollbar.grid(row=0, column=1, sticky="ns")

        details_frame = ttk.Frame(content)
        details_frame.columnconfigure(0, weight=1)
        details_frame.rowconfigure(1, weight=1)

        ttk.Label(
            details_frame,
            text="Selected record details",
            font=("Calibri", 11, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=4, pady=(4, 2))

        details = tk.Text(
            details_frame,
            wrap=tk.WORD,
            font=("Consolas", 10),
            state=tk.DISABLED,
        )
        details_scrollbar = ttk.Scrollbar(
            details_frame,
            orient="vertical",
            command=details.yview,
        )
        details.configure(yscrollcommand=details_scrollbar.set)
        details.grid(row=1, column=0, sticky="nsew")
        details_scrollbar.grid(row=1, column=1, sticky="ns")

        content.add(list_frame, weight=1)
        content.add(details_frame, weight=2)

        for index, (action, changed_at, snapshot) in enumerate(records):
            history_tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(changed_at, action),
            )

        def show_selected_details(event=None):
            selection = history_tree.selection()
            if not selection:
                return

            index = int(selection[0])
            snapshot = records[index][2]

            try:
                parsed = json.loads(snapshot)
                if isinstance(parsed, dict):
                    readable = "\n".join(
                        f"{key.replace('_', ' ').title()}: {value}"
                        for key, value in parsed.items()
                    )
                else:
                    readable = json.dumps(
                        parsed,
                        indent=2,
                        ensure_ascii=False,
                    )
            except (TypeError, json.JSONDecodeError):
                readable = str(snapshot)

            details.configure(state=tk.NORMAL)
            details.delete("1.0", tk.END)
            details.insert("1.0", readable)
            details.configure(state=tk.DISABLED)

        history_tree.bind(
            "<<TreeviewSelect>>",
            show_selected_details,
        )

        if records:
            first_item = history_tree.get_children()[0]
            history_tree.selection_set(first_item)
            history_tree.focus(first_item)
            show_selected_details()
        else:
            details.configure(state=tk.NORMAL)
            details.insert(
                "1.0",
                "No history is available for this employee.",
            )
            details.configure(state=tk.DISABLED)

    def change_password():
        current_password = simpledialog.askstring(
            "Change Password",
            "Current password:",
            show="*",
        )
        if current_password is None:
            return

        new_password = simpledialog.askstring(
            "Change Password",
            "New password (at least 10 characters):",
            show="*",
        )
        if new_password is None:
            return

        confirmation = simpledialog.askstring(
            "Change Password",
            "Confirm new password:",
            show="*",
        )
        if confirmation is None:
            return

        if new_password != confirmation:
            messagebox.showerror(
                "Password",
                "The new passwords do not match.",
            )
            return

        try:
            db.change_admin_password(current_password, new_password)
        except (DatabaseError, ValueError, sqlite.DatabaseError) as error:
            messagebox.showerror("Password Change Failed", str(error))
            return

        messagebox.showinfo(
            "Password",
            "Administrator password changed. Future backups will use it.",
        )

    actions = [
        ("Add", add_employee, "#16a085"),
        ("Update", update_employee, "#2980b9"),
        ("Delete", delete_employee, "#c0392b"),
        ("Clear", clear_form, "#f39c12"),
        ("History", show_history, "#8e44ad"),
        ("Export CSV", export_csv, "#34495e"),
        ("Backup", backup_database, "#34495e"),
        ("Restore", restore_database, "#7f8c8d"),
        ("Change Password", change_password, "#2c3e50"),
    ]

    buttons = [
        tk.Button(
            button_frame,
            text=label,
            command=command,
            bg=color,
            fg="white",
            bd=0,
            padx=8,
            pady=5,
            font=("Calibri", 10, "bold"),
        )
        for label, command, color in actions
    ]

    last_compact = None

    def update_layout(event=None):
        nonlocal last_compact

        compact = root.winfo_width() < 850
        if compact == last_compact:
            return
        last_compact = compact

        for _, widget in fields:
            widget.grid_forget()
        for label in field_labels:
            label.grid_forget()
        address_label.grid_forget()
        address.grid_forget()

        for column in range(4):
            form.grid_columnconfigure(column, weight=0)

        if compact:
            form.grid_columnconfigure(1, weight=1)

            for index, (_, widget) in enumerate(fields):
                field_labels[index].grid(
                    row=index,
                    column=0,
                    padx=3,
                    pady=2,
                    sticky="w",
                )
                widget.grid(
                    row=index,
                    column=1,
                    padx=3,
                    pady=2,
                    sticky="ew",
                )

            address_row = len(fields)
            address_label.grid(
                row=address_row,
                column=0,
                padx=3,
                pady=2,
                sticky="w",
            )
            address.grid(
                row=address_row + 1,
                column=0,
                columnspan=2,
                padx=3,
                pady=2,
                sticky="ew",
            )
            button_columns = 2
        else:
            form.grid_columnconfigure(1, weight=1)
            form.grid_columnconfigure(3, weight=1)

            for index, (_, widget) in enumerate(fields):
                row, pair = divmod(index, 2)
                label_column = pair * 2

                field_labels[index].grid(
                    row=row,
                    column=label_column,
                    padx=3,
                    pady=3,
                    sticky="w",
                )
                widget.grid(
                    row=row,
                    column=label_column + 1,
                    padx=3,
                    pady=3,
                    sticky="ew",
                )

            address_label.grid(
                row=5,
                column=0,
                padx=3,
                pady=2,
                sticky="w",
            )
            address.grid(
                row=6,
                column=0,
                columnspan=4,
                padx=3,
                pady=2,
                sticky="ew",
            )
            button_columns = 4

        for index, button in enumerate(buttons):
            button.grid_forget()
            button_frame.grid_columnconfigure(index, weight=0)

        for column in range(button_columns):
            button_frame.grid_columnconfigure(column, weight=1)

        for index, button in enumerate(buttons):
            button.grid(
                row=index // button_columns,
                column=index % button_columns,
                padx=3,
                pady=3,
                sticky="ew",
            )

    tree.bind("<ButtonRelease-1>", select_employee)
    search_text.trace_add("write", lambda *_: refresh())
    root.bind("<Configure>", update_layout)
    root.after(0, update_layout)
    refresh()


def show_login():
    global db

    clear_window()
    root.title("Administrator Login")
    root.geometry("420x320")
    root.minsize(360, 260)

    try:
        state = Database.inspect_state(DATABASE_FILE)
    except (DatabaseError, OSError, sqlite.DatabaseError) as error:
        messagebox.showerror("Database Error", str(error))
        root.destroy()
        return

    if state == "invalid":
        messagebox.showerror(
            "Database Error",
            "Employee.db is not a recognized employee database.",
        )
        root.destroy()
        return

    first_setup = state in ("new", "unencrypted_setup")
    title = (
        "Create Administrator Password"
        if first_setup
        else "Administrator Login"
    )

    tk.Label(
        root,
        text=title,
        font=("Calibri", 17, "bold"),
        bg="#2c3e50",
        fg="white",
    ).pack(padx=24, pady=(24, 12))

    tk.Label(
        root,
        text="Password",
        bg="#2c3e50",
        fg="white",
    ).pack()

    password = tk.Entry(root, show="*", font=("Calibri", 13), width=28)
    password.pack(padx=24, pady=6)

    confirm = None
    if first_setup:
        tk.Label(
            root,
            text="Confirm password",
            bg="#2c3e50",
            fg="white",
        ).pack()
        confirm = tk.Entry(root, show="*", font=("Calibri", 13), width=28)
        confirm.pack(padx=24, pady=6)

    def submit():
        global db

        value = password.get()

        if first_setup:
            if len(value) < 10:
                messagebox.showerror(
                    "Password",
                    "Use a password with at least 10 characters.",
                )
                return
            if value != confirm.get():
                messagebox.showerror(
                    "Password",
                    "Passwords do not match.",
                )
                return

        try:
            db = Database.authenticate(
                DATABASE_FILE,
                value,
                setup=first_setup,
            )
        except (
            DatabaseError,
            OSError,
            ValueError,
            sqlite.DatabaseError,
        ) as error:
            messagebox.showerror("Login Failed", str(error))
            password.delete(0, tk.END)
            password.focus_set()
            return

        try:
            db.create_startup_backup()
        except (
            DatabaseError,
            OSError,
            ValueError,
            sqlite.DatabaseError,
        ) as error:
            messagebox.showerror(
                "Automatic Backup Failed",
                "The database opened, but its startup backup could not be created:\n"
                f"{error}",
            )

        build_app()

    tk.Button(
        root,
        text="Continue",
        command=submit,
        font=("Calibri", 12, "bold"),
        padx=14,
        pady=5,
    ).pack(pady=18)

    password.bind("<Return>", lambda event: submit())
    if confirm is not None:
        confirm.bind("<Return>", lambda event: submit())
    password.focus_set()


show_login()
root.mainloop()
