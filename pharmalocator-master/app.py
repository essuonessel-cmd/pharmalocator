import os
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

# ── Configuration ────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "pharmalocator.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "pharmalocator-dev-secret-key")


# ── Database helpers ─────────────────────────────────────────
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA journal_mode=WAL")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pharmacies (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            pharmacyname  TEXT NOT NULL UNIQUE,
            ownerdetails  TEXT NOT NULL,
            location      TEXT NOT NULL,
            contactnumber TEXT NOT NULL,
            emailaddress  TEXT NOT NULL,
            legalstatus   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT NOT NULL UNIQUE,
            password     TEXT NOT NULL,
            emailaddress TEXT NOT NULL UNIQUE
        );
    """)
    db.commit()
    db.close()


# ── Auth decorator ───────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ── Routes ───────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


# ── Register ─────────────────────────────────────────────────
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username  = request.form.get("username", "").strip()
        email     = request.form.get("email", "").strip()
        password  = request.form.get("password", "")
        confirm   = request.form.get("confirm_password", "")

        if not all([username, email, password, confirm]):
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        db = get_db()
        existing = db.execute(
            "SELECT id FROM users WHERE username = ? OR emailaddress = ?",
            (username, email)
        ).fetchone()

        if existing:
            flash("Username or email already in use.", "danger")
            return render_template("register.html")

        hashed = generate_password_hash(password)
        db.execute(
            "INSERT INTO users (username, password, emailaddress) VALUES (?, ?, ?)",
            (username, hashed, email)
        )
        db.commit()
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# ── Login ─────────────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("login.html")

        db   = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE emailaddress = ?", (email,)
        ).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user_id"]  = user["id"]
            session["username"] = user["username"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# ── Logout ────────────────────────────────────────────────────
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ── User dashboard ────────────────────────────────────────────
@app.route("/dashboard")
@login_required
def dashboard():
    db         = get_db()
    pharmacies = db.execute("SELECT * FROM pharmacies").fetchall()
    return render_template("dashboard.html", pharmacies=pharmacies)


# ── Admin dashboard ───────────────────────────────────────────
@app.route("/admin")
@login_required
def admin_dashboard():
    db         = get_db()
    pharmacies = db.execute("SELECT * FROM pharmacies").fetchall()
    users      = db.execute("SELECT id, username, emailaddress FROM users").fetchall()
    return render_template("admin_dashboard.html", pharmacies=pharmacies, users=users)


# ── Pharmacies list (public) ──────────────────────────────────
@app.route("/pharmacies")
def pharmacies():
    db         = get_db()
    location   = request.args.get("location", "").strip()
    if location:
        rows = db.execute(
            "SELECT * FROM pharmacies WHERE location LIKE ?",
            (f"%{location}%",)
        ).fetchall()
    else:
        rows = db.execute("SELECT * FROM pharmacies").fetchall()
    return render_template("pharmacies.html", pharmacies=rows, query=location)


# ── Pharmacy detail ───────────────────────────────────────────
@app.route("/pharmacies/<int:pharmacy_id>")
def pharmacy_details(pharmacy_id):
    db       = get_db()
    pharmacy = db.execute(
        "SELECT * FROM pharmacies WHERE id = ?", (pharmacy_id,)
    ).fetchone()
    if not pharmacy:
        flash("Pharmacy not found.", "danger")
        return redirect(url_for("pharmacies"))
    return render_template("pharmacy_details.html", pharmacy=pharmacy)


# ── Add pharmacy (admin) ──────────────────────────────────────
@app.route("/admin/add", methods=["GET", "POST"])
@login_required
def add_pharmacy():
    if request.method == "POST":
        name    = request.form.get("pharmacyname", "").strip()
        owner   = request.form.get("ownerdetails", "").strip()
        loc     = request.form.get("location", "").strip()
        contact = request.form.get("contactnumber", "").strip()
        email   = request.form.get("emailaddress", "").strip()
        legal   = request.form.get("legalstatus", "").strip()

        if not all([name, owner, loc, contact, email, legal]):
            flash("All fields are required.", "danger")
            return redirect(url_for("add_pharmacy"))

        db = get_db()
        try:
            db.execute(
                """INSERT INTO pharmacies
                   (pharmacyname, ownerdetails, location, contactnumber, emailaddress, legalstatus)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, owner, loc, contact, email, legal)
            )
            db.commit()
            flash("Pharmacy added successfully.", "success")
        except sqlite3.IntegrityError:
            flash("A pharmacy with that name already exists.", "danger")

        return redirect(url_for("admin_dashboard"))

    return render_template("admin_dashboard.html")


# ── Delete pharmacy (admin) ───────────────────────────────────
@app.route("/admin/delete/<int:pharmacy_id>", methods=["POST"])
@login_required
def delete_pharmacy(pharmacy_id):
    db = get_db()
    db.execute("DELETE FROM pharmacies WHERE id = ?", (pharmacy_id,))
    db.commit()
    flash("Pharmacy deleted.", "info")
    return redirect(url_for("admin_dashboard"))


# ── Entry point ───────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
