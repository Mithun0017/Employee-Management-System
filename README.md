# 🧑‍💼 Employee Management System

A desktop application for managing employee records, built with **Python**, **Tkinter**, and **SQLCipher**. All data is stored in an **encrypted database** protected by an administrator password, with change history, automatic backups, and CSV export built in.

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-Tkinter-informational)
![Database](https://img.shields.io/badge/Database-SQLCipher-0b7285)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

---

## ✨ Features

- **🔐 Encrypted storage**: the database is encrypted at rest with SQLCipher, using the administrator password as the key.
- **🔑 Administrator login**: first launch prompts you to create a password (minimum 10 characters); later launches require it.
- **♻️ Automatic migration**: an existing unencrypted `Employee.db` is detected and converted to an encrypted database on first login.
- **👥 Full CRUD**: add, update, and delete employee records from a responsive form.
- **✅ Input validation**: checks age (1 to 120), joining date (`YYYY-MM-DD`), email format, and contact number format.
- **🚫 Duplicate protection**: prevents two employees from sharing the same email or contact number.
- **🔎 Live search**: filter the table across every column as you type.
- **↕️ Sortable columns**: click any column header to sort (numeric sorting for ID and Age).
- **📊 Dashboard**: shows total employees, a breakdown by status (Active / On Leave / Former), and department count.
- **🕓 Change history**: every add, update, and delete is logged with a timestamp and a full snapshot of the record.
- **📤 CSV export**: export the currently visible records to a UTF-8 CSV file.
- **💾 Backup & restore**: create encrypted backups on demand, plus an automatic backup on every login.
- **🔄 Password change**: rotate the administrator password, which re-keys the database.
- **📐 Responsive layout**: the form switches between a two-column and a compact layout based on window width.

---

## 🖼️ Screenshots

<table>
  <tr>
    <td><img src="screenshots/1.png" width="32%"></td>
    <td><img src="screenshots/2.png" width="32%"></td>
    <td><img src="screenshots/3.png" width="32%"></td>
  </tr>
</table>

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|------------|
| Language  | Python 3 |
| GUI       | Tkinter / ttk |
| Database  | SQLite with SQLCipher encryption (`sqlcipher3`) |
| Hashing   | PBKDF2-HMAC-SHA256 (310,000 iterations) for admin password verification |

---

## 📁 Project Structure

```
employee-management-system/
├── main.py        # Tkinter GUI: login screen, main window, dialogs
├── db.py          # Database layer: encryption, CRUD, history, backup/restore
└── Employee.db    # Encrypted database (created on first run)
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.8 or newer
- Tkinter (bundled with most Python installers; on Debian/Ubuntu install it with `sudo apt install python3-tk`)
- The `sqlcipher3` package

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/Mithun0017/employee-management-system.git
cd employee-management-system

# 2. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install sqlcipher3
```

> **Note:** if `pip install sqlcipher3` fails on your platform, try `pip install sqlcipher3-binary`, or install the SQLCipher development libraries for your OS first.

### Run

```bash
python main.py
```

---

## 📖 Usage

### First launch
1. Enter and confirm an administrator password (at least **10 characters**).
2. The encrypted `Employee.db` is created and the main window opens.

### Subsequent launches
Enter the administrator password to unlock the database. A timestamped backup is saved to the `backups/` folder automatically.

### Managing employees

| Button | Action |
|--------|--------|
| **Add** | Save the form as a new employee |
| **Update** | Save changes to the selected employee |
| **Delete** | Remove the selected employee (asks for confirmation) |
| **Clear** | Reset the form and selection |
| **History** | View the full change log of the selected employee |
| **Export CSV** | Export the visible table rows to a `.csv` file |
| **Backup** | Save an encrypted copy of the database |
| **Restore** | Replace the current database with a backup |
| **Change Password** | Update the administrator password |

Click a row in the table to load it into the form for editing.

### Employee fields

`Name` · `Age` · `Date of Joining (YYYY-MM-DD)` · `Email` · `Gender` · `Contact` · `Department` · `Job Title` · `Status` · `Address`

---

## 🔒 Security Notes

- The database file is encrypted with **SQLCipher**; without the password, its contents cannot be read.
- The administrator password is also stored as a salted **PBKDF2-HMAC-SHA256** hash for verification.
- Backups are encrypted with the password that was active when they were created. **To restore a backup you must know that password.** If you forget the password, the data cannot be recovered.
- Restoring a backup keeps your *current* admin password and re-keys the restored data to it.

---

## 🗺️ Possible Improvements

- Multiple user accounts with role-based access
- Photo / document attachments per employee
- Advanced filters (by department, status, or joining date range)
- Import from CSV
- Packaged executable via PyInstaller

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome. Feel free to open an issue or submit a pull request.

---

## 👨‍💻 Author

**Mithun**

[![GitHub](https://img.shields.io/badge/GitHub-Mithun0017-181717?logo=github)](https://github.com/Mithun0017)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Mithun0017-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/Mithun0017)
[![Email](https://img.shields.io/badge/Email-mithun200617%40gmail.com-D14836?logo=gmail&logoColor=white)](mailto:mithun200617@gmail.com)

⭐ If you found this project useful, consider giving it a star!
