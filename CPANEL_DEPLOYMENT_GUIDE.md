# Complete Step-by-Step Guide: Deploying on cPanel

This application is built with **Vue.js 3**, **FastAPI**, and an **SQL Database** (SQLite / MySQL) and is configured to run on cPanel using CloudLinux **"Setup Python App"** via `passenger_wsgi.py`.

---

## 📋 Prerequisites on cPanel
Ensure your cPanel account has:
- **"Setup Python App"** (Phusion Passenger / CloudLinux) enabled.
- Python 3.10, 3.11, or 3.12 support.
- File Manager or FTP access.

---

## 🚀 Step 1: Upload Project Files to cPanel

1. In your local folder, zip the project files (or upload directly via FTP / Git / cPanel File Manager).
   Include:
   - `backend/`
   - `static/`
   - `passenger_wsgi.py`
   - `.htaccess`
   - `requirements.txt`
   - `schema.sql`
   - `.env.example`
2. Extract the files into your desired directory on cPanel (for example: `/home/username/cv_dashboard` or `/home/username/public_html`).

---

## 🐍 Step 2: Configure "Setup Python App" in cPanel

1. Log in to your **cPanel**.
2. Under the **Software** section, click **"Setup Python App"**.
3. Click **"Create Application"**:
   - **Python version**: Select `3.10`, `3.11`, or `3.12`.
   - **Application root**: Enter the folder path where you uploaded files (e.g. `cv_dashboard` or `public_html`).
   - **Application URL**: Select your domain or subdomain (e.g., `cv.yourdomain.com` or `yourdomain.com/cv`).
   - **Application startup file**: `passenger_wsgi.py`
   - **Application Entry point**: `application`
4. Click **"Create"**.

---

## 📦 Step 3: Install Required Python Packages

1. In the **Setup Python App** interface, look at the top where it says:
   `Enter to the virtual environment. To enter virtual environment, run the command:`
   Copy that command.
2. Open **Terminal** in cPanel (or connect via SSH) and paste the command to activate the virtualenv.
3. Run:
   ```bash
   pip install -r requirements.txt
   ```
4. This installs: `fastapi`, `uvicorn`, `pymupdf`, `python-docx`, `openpyxl`, `reportlab`, `python-multipart`, `pymysql`, `a2wsgi`.

---

## 🗄️ Step 4: Database Setup (SQLite or MySQL)

### Option A: SQLite (Recommended — 0 Configuration Needed!)
By default, the application uses **SQLite** (`hr_dashboard.sqlite3`).
- It creates the SQL table automatically on startup!
- No database credentials or phpMyAdmin setup required.

### Option B: MySQL / MariaDB (via cPanel phpMyAdmin)
If you prefer MySQL on cPanel:
1. Go to **cPanel > MySQL Databases** and create a new database & user (e.g. `myuser_hrdb`).
2. Go to **phpMyAdmin**, select your new database, and click **Import**.
3. Import the provided [`schema.sql`](file:///schema.sql) file.
4. In your application root, create a file named `.env` (or copy from `.env.example`):
   ```ini
   DB_TYPE=mysql
   DB_HOST=localhost
   DB_USER=myuser_dbuser
   DB_PASS=your_strong_password
   DB_NAME=myuser_hrdb
   DB_PORT=3306
   ```

---

## 🔄 Step 5: Restart the Application in cPanel

1. Go back to **Setup Python App** in cPanel.
2. Click the **"Restart"** button next to your application.
3. Open your domain URL in your browser:
   🎉 Your **Vue.js HR CV Intelligence & ATS Dashboard** is live!

---

## 💡 Key Highlights
- **Zero Dummy Data**: The SQL database starts completely clean and ready for real candidate uploads.
- **Frontend**: Native **Vue.js 3** reactive dashboard runs directly in any browser without needing Node.js or npm builds on cPanel!
- **Exports**: Immediate 1-click downloads for **Excel (.xlsx)**, **Word (.docx)**, and **PDF (.pdf)**.
