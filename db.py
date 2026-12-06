import hashlib
import hmac
import json
import os
import re
import shutil
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path

from sqlcipher3 import dbapi2 as sqlite


class DatabaseError(Exception):
    pass


def _sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


class Database:
    def __init__(self, path, connection, key):
        self.path = str(path)
        self.con = connection
        self.cur = connection.cursor()
        self.key = key

    @staticmethod
    def inspect_state(path):
        path = Path(path)
        if not path.exists():
            return "new"

        connection = sqlite.connect(str(path))
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
        except sqlite.DatabaseError:
            return "encrypted"
        finally:
            connection.close()

        if "employees" not in tables:
            return "invalid"
        if "admin_account" in tables:
            has_admin = connection_has_admin(path)
            if has_admin:
                return "unencrypted_login"
        return "unencrypted_setup"

    @staticmethod
    def _connect_encrypted(path, password):
        connection = sqlite.connect(str(path))
        try:
            connection.execute(f"PRAGMA key = {_sql_literal(password)}")
            connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            return connection
        except sqlite.DatabaseError as error:
            connection.close()
            raise DatabaseError("Incorrect password or unreadable database.") from error

    @classmethod
    def authenticate(cls, path, password, setup=False):
        path = Path(path)
        state = cls.inspect_state(path)

        if state == "invalid":
            raise DatabaseError(
                "The database file is not a recognized employee database."
            )

        if state == "new":
            if not setup:
                raise DatabaseError("Create an administrator password first.")
            path.parent.mkdir(parents=True, exist_ok=True)
            connection = cls._connect_encrypted(path, password)
            database = cls(str(path), connection, password)
            database._initialize()
            database.set_admin_password(password)
            return database

        if state in ("unencrypted_setup", "unencrypted_login"):
            if state == "unencrypted_setup" and not setup:
                raise DatabaseError("Create an administrator password first.")
            if state == "unencrypted_login" and setup:
                raise DatabaseError("This database already has an administrator.")

            connection = sqlite.connect(str(path))
            database = cls(str(path), connection, None)
            database._initialize()

            if state == "unencrypted_login":
                if not database.verify_admin_password(password):
                    connection.close()
                    raise DatabaseError("Incorrect administrator password.")
            else:
                database.set_admin_password(password)

            database._encrypt_existing_file(password)
            return cls._open_and_initialize(str(path), password)

        if state == "encrypted":
            if setup:
                raise DatabaseError("This database already exists.")
            database = cls._open_and_initialize(str(path), password)
            if not database.verify_admin_password(password):
                database.con.close()
                raise DatabaseError("Incorrect administrator password.")
            return database

        raise DatabaseError("Unable to determine the database state.")

    @classmethod
    def _open_and_initialize(cls, path, password):
        connection = cls._connect_encrypted(path, password)
        database = cls(path, connection, password)
        database._initialize()
        return database

    def _initialize(self):
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY,
                name TEXT,
                age TEXT,
                doj TEXT,
                email TEXT,
                gender TEXT,
                contact TEXT,
                address TEXT
            )
        """)

        existing = {
            row[1] for row in self.cur.execute("PRAGMA table_info(employees)")
        }
        for column in ("department", "job_title", "status"):
            if column not in existing:
                self.cur.execute(
                    f"ALTER TABLE employees ADD COLUMN {column} TEXT DEFAULT ''"
                )

        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS employee_history (
                id INTEGER PRIMARY KEY,
                employee_id INTEGER,
                action TEXT NOT NULL,
                changed_at TEXT NOT NULL,
                snapshot TEXT NOT NULL
            )
        """)
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS admin_account (
                username TEXT PRIMARY KEY,
                salt BLOB NOT NULL,
                password_hash BLOB NOT NULL
            )
        """)
        self.con.commit()

    def _record_history(self, employee_id, action, row):
        columns = (
            "id", "name", "age", "doj", "email", "gender", "contact",
            "address", "department", "job_title", "status",
        )
        self.cur.execute(
            """INSERT INTO employee_history
               (employee_id, action, changed_at, snapshot)
               VALUES (?, ?, ?, ?)""",
            (
                employee_id,
                action,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                json.dumps(dict(zip(columns, row))),
            ),
        )

    def fetch(self):
        return self.cur.execute(
            "SELECT * FROM employees ORDER BY id"
        ).fetchall()

    def insert(self, values):
        self.cur.execute(
            """INSERT INTO employees
               (name, age, doj, email, gender, contact, address,
                department, job_title, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            values,
        )
        employee_id = self.cur.lastrowid
        row = self.cur.execute(
            "SELECT * FROM employees WHERE id=?", (employee_id,)
        ).fetchone()
        self._record_history(employee_id, "Added", row)
        self.con.commit()

    def update(self, employee_id, values):
        self.cur.execute(
            """UPDATE employees
               SET name=?, age=?, doj=?, email=?, gender=?, contact=?, address=?,
                   department=?, job_title=?, status=?
               WHERE id=?""",
            (*values, employee_id),
        )
        row = self.cur.execute(
            "SELECT * FROM employees WHERE id=?", (employee_id,)
        ).fetchone()
        if row:
            self._record_history(employee_id, "Updated", row)
        self.con.commit()

    def remove(self, employee_id):
        row = self.cur.execute(
            "SELECT * FROM employees WHERE id=?", (employee_id,)
        ).fetchone()
        if row:
            self._record_history(employee_id, "Deleted", row)
            self.cur.execute("DELETE FROM employees WHERE id=?", (employee_id,))
            self.con.commit()

    def duplicate_exists(self, email, contact, exclude_id=None):
        email_key = email.strip().casefold()
        contact_key = re.sub(r"\D", "", contact)

        for row in self.fetch():
            if exclude_id is not None and row[0] == exclude_id:
                continue
            if str(row[4] or "").strip().casefold() == email_key:
                return "email"
            if re.sub(r"\D", "", str(row[6] or "")) == contact_key:
                return "contact"
        return None

    def history(self, employee_id):
        return self.cur.execute(
            """SELECT action, changed_at, snapshot FROM employee_history
               WHERE employee_id=? ORDER BY id DESC""",
            (employee_id,),
        ).fetchall()

    def dashboard(self):
        rows = self.fetch()
        statuses = {"Active": 0, "On Leave": 0, "Former": 0}
        departments = set()

        for row in rows:
            employee_status = row[10] or "Active"
            statuses[employee_status] = statuses.get(employee_status, 0) + 1
            if row[8]:
                departments.add(row[8].strip())

        return len(rows), statuses, len(departments)

    def verify_admin_password(self, password):
        record = self.cur.execute(
            """SELECT salt, password_hash FROM admin_account
               WHERE username='admin'"""
        ).fetchone()
        if not record:
            return False

        salt, expected = record
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 310_000
        )
        return hmac.compare_digest(actual, expected)

    def set_admin_password(self, password):
        salt = os.urandom(16)
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, 310_000
        )
        self.cur.execute(
            """INSERT OR REPLACE INTO admin_account
               (username, salt, password_hash)
               VALUES ('admin', ?, ?)""",
            (salt, password_hash),
        )
        self.con.commit()

    def change_admin_password(self, current_password, new_password):
        if not self.verify_admin_password(current_password):
            raise DatabaseError("The current password is incorrect.")
        if len(new_password) < 10:
            raise ValueError("Use a password with at least 10 characters.")

        old_key = self.key
        self.cur.execute(f"PRAGMA rekey = {_sql_literal(new_password)}")
        try:
            self.set_admin_password(new_password)
            self.key = new_password
        except Exception:
            self.cur.execute(f"PRAGMA rekey = {_sql_literal(old_key)}")
            raise

    def _encrypt_existing_file(self, password):
        self.con.commit()
        self.con.execute("PRAGMA journal_mode=DELETE")

        handle, temporary_path = tempfile.mkstemp(
            prefix="employee-encrypted-",
            suffix=".db",
            dir=str(Path(self.path).parent),
        )
        os.close(handle)
        os.remove(temporary_path)

        attached = False
        try:
            self.cur.execute(
                f"ATTACH DATABASE {_sql_literal(temporary_path)} "
                f"AS encrypted KEY {_sql_literal(password)}"
            )
            attached = True
            self.cur.execute("SELECT sqlcipher_export('encrypted')")
            self.cur.execute("DETACH DATABASE encrypted")
            attached = False
            self.con.close()
            os.replace(temporary_path, self.path)
        except Exception as error:
            if attached:
                try:
                    self.cur.execute("DETACH DATABASE encrypted")
                except sqlite.DatabaseError:
                    pass
            try:
                self.con.close()
            except sqlite.DatabaseError:
                pass
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
            raise DatabaseError(f"Could not encrypt the existing database: {error}") from error

    def backup(self, destination):
        destination = str(destination)
        if Path(destination).resolve() == Path(self.path).resolve():
            raise ValueError("Choose a backup file different from the active database.")

        self.con.commit()
        attached = False
        try:
            self.cur.execute(
                f"ATTACH DATABASE {_sql_literal(destination)} "
                f"AS backup KEY {_sql_literal(self.key)}"
            )
            attached = True
            self.cur.execute("SELECT sqlcipher_export('backup')")
            self.cur.execute("DETACH DATABASE backup")
            attached = False
        except sqlite.DatabaseError as error:
            if attached:
                try:
                    self.cur.execute("DETACH DATABASE backup")
                except sqlite.DatabaseError:
                    pass
            raise DatabaseError(f"Backup failed: {error}") from error

    def create_startup_backup(self):
        backup_dir = Path(self.path).parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = backup_dir / f"Employee_{timestamp}.db"
        self.backup(destination)
        return destination

    def restore(self, source, backup_password):
        source = Path(source).resolve()
        if source == Path(self.path).resolve():
            raise ValueError("Select a backup file, not the active database.")

        handle, temporary_path = tempfile.mkstemp(
            prefix="employee-restore-",
            suffix=".db",
            dir=str(Path(self.path).parent),
        )
        os.close(handle)

        try:
            shutil.copy2(source, temporary_path)
            restored = self._open_and_initialize(temporary_path, backup_password)

            required = {
                "id", "name", "age", "doj", "email",
                "gender", "contact", "address",
            }
            columns = {
                row[1] for row in restored.cur.execute("PRAGMA table_info(employees)")
            }
            if not required.issubset(columns):
                restored.con.close()
                raise ValueError("The selected file is not a valid employee backup.")

            if restored.key != self.key:
                restored.cur.execute(f"PRAGMA rekey = {_sql_literal(self.key)}")
                restored.key = self.key
            restored.set_admin_password(self.key)
            restored.con.close()

            self.con.close()
            os.replace(temporary_path, self.path)
            self.con = self._connect_encrypted(self.path, self.key)
            self.cur = self.con.cursor()
            self._initialize()
        except Exception:
            if os.path.exists(temporary_path):
                os.remove(temporary_path)
            if getattr(self, "con", None) is None:
                self.con = self._connect_encrypted(self.path, self.key)
                self.cur = self.con.cursor()
            raise


def connection_has_admin(path):
    connection = sqlite.connect(str(path))
    try:
        return connection.execute(
            "SELECT 1 FROM admin_account WHERE username='admin'"
        ).fetchone() is not None
    except sqlite.DatabaseError:
        return False
    finally:
        connection.close()
