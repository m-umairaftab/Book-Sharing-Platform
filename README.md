# Book Sharing Platform (CS619 Final Year Project)

A community-driven web application built with **Flask (Python)** that allows users to share both physical and digital books. This platform facilitates offline book borrowing through a structured request system and provides instant access to shared digital resources.

---

## 🚀 Features

### 🏢 Physical Books
- **Location-Based**: Users can list books with specific location notes.
- **Request System**: Borrowers propose a date, time, and specific location for the exchange.
- **Workflow**: Owners can **Accept**, **Reject**, or mark a book as **Returned** once the transaction is complete.

### 💻 Digital Books
- **Instant Access**: Upload PDF/EPUB files or provide external download links.
- **Automatic Borrowing**: Once a digital book request is approved, the borrower gets direct access to the resource.

### 🛠️ Admin Dashboard
- **Central Management**: Admins can monitor all users and listed books.
- **Moderation**: Ability to delete inappropriate content or inactive books.

---

## ⚙️ Installation & Setup

### 1. Clone or Download
Ensure you are in the project root directory (`/App`).

### 2. Create & Activate Virtual Environment
Keeping dependencies isolated is a best practice.
```bash
# MacOS/Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Initialization
The database table schema is automatically created on the first run using `SQLAlchemy`. To manually check and sync the schema:
```bash
python check_db.py
```

### 5. Run the Application
```bash
python run.py
```
Access the platform at: **http://127.0.0.1:5000**

---

## 📁 Project Structure

- `/app`: Main application package (Models, Routes, Business Logic).
- `/app/templates`: Jinja2 HTML templates.
- `/app/static`: CSS styles and user upload directory.
- `config.py`: Central configuration for Secret Keys and Database URIs.
- `run.py`: Application entry point.

---

## 🛡️ Security
- **Password Hashing**: Uses `Werkzeug` security for hashing user passwords.
- **Access Control**: Role-based access (Member/Admin) using `Flask-Login`.

---

**University**: Virtual University 
**Course**: CS619 - Final Year Project