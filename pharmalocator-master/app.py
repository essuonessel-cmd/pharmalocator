import os
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, g, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

# ── Configuration ─────────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "pharmalocator.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "pharmalocator-dev-secret-key")


# ── Database helpers ───────────────────────────────────────────────────────────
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
        CREATE TABLE IF NOT EXISTS users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT NOT NULL UNIQUE,
            password     TEXT NOT NULL,
            emailaddress TEXT NOT NULL UNIQUE,
            is_admin     INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS pharmacies (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            pharmacyname    TEXT NOT NULL UNIQUE,
            ownerdetails    TEXT NOT NULL,
            location        TEXT NOT NULL,
            contactnumber   TEXT NOT NULL,
            emailaddress    TEXT NOT NULL,
            legalstatus     TEXT NOT NULL,
            license_number  TEXT,
            lat             REAL,
            lng             REAL,
            status          TEXT NOT NULL DEFAULT 'pending'
        );
    """)

    # Migrate existing tables if columns are missing
    cols_users = [r[1] for r in db.execute("PRAGMA table_info(users)").fetchall()]
    if "is_admin" not in cols_users:
        db.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")

    cols_pharm = [r[1] for r in db.execute("PRAGMA table_info(pharmacies)").fetchall()]
    if "lat" not in cols_pharm:
        db.execute("ALTER TABLE pharmacies ADD COLUMN lat REAL")
    if "lng" not in cols_pharm:
        db.execute("ALTER TABLE pharmacies ADD COLUMN lng REAL")
    if "status" not in cols_pharm:
        db.execute("ALTER TABLE pharmacies ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'")
    if "license_number" not in cols_pharm:
        db.execute("ALTER TABLE pharmacies ADD COLUMN license_number TEXT")

    # Create default admin account if it doesn't exist
    existing_admin = db.execute(
        "SELECT id FROM users WHERE username = 'admin'"
    ).fetchone()

    if not existing_admin:
        hashed = generate_password_hash("Admin@1234")
        db.execute(
            """INSERT INTO users (username, password, emailaddress, is_admin)
               VALUES ('admin', ?, 'admin@pharmalocate.com', 1)""",
            (hashed,)
        )

    db.commit()
    db.close()


# ── Decorators ─────────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in.", "warning")
            return redirect(url_for("login"))
        if not session.get("is_admin"):
            flash("Access denied. Admins only.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return decorated


# ── Public routes ──────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/pharmacies")
def pharmacies():
    db       = get_db()
    location = request.args.get("location", "").strip()
    if location:
        rows = db.execute(
            "SELECT * FROM pharmacies WHERE status = 'approved' AND location LIKE ?",
            (f"%{location}%",)
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM pharmacies WHERE status = 'approved'"
        ).fetchall()
    # Convert Row objects to dicts so Jinja's tojson filter can serialize them
    pharmacies_list = [dict(r) for r in rows]
    return render_template("pharmacies.html", pharmacies=pharmacies_list, query=location)


@app.route("/pharmacies/<int:pharmacy_id>")
def pharmacy_details(pharmacy_id):
    db       = get_db()
    pharmacy = db.execute(
        "SELECT * FROM pharmacies WHERE id = ? AND status = 'approved'",
        (pharmacy_id,)
    ).fetchone()
    if not pharmacy:
        flash("Pharmacy not found.", "danger")
        return redirect(url_for("pharmacies"))
    return render_template("pharmacy_details.html", pharmacy=pharmacy)


# API endpoint — returns approved pharmacies as JSON for the map
@app.route("/api/pharmacies")
def api_pharmacies():
    db   = get_db()
    rows = db.execute(
        "SELECT id, pharmacyname, location, contactnumber, lat, lng FROM pharmacies WHERE status = 'approved'"
    ).fetchall()
    data = [dict(r) for r in rows]
    return jsonify(data)


# ── Auth ───────────────────────────────────────────────────────────────────────

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm_password", "")

        if not all([username, email, password, confirm]):
            flash("All fields are required.", "danger")
            return render_template("register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("register.html")

        db       = get_db()
        existing = db.execute(
            "SELECT id FROM users WHERE username = ? OR emailaddress = ?",
            (username, email)
        ).fetchone()

        if existing:
            flash("Username or email already in use.", "danger")
            return render_template("register.html")

        db.execute(
            "INSERT INTO users (username, password, emailaddress) VALUES (?, ?, ?)",
            (username, generate_password_hash(password), email)
        )
        db.commit()
        flash("Account created! You can now log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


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
            session["is_admin"] = bool(user["is_admin"])
            flash(f"Welcome back, {user['username']}!", "success")
            if user["is_admin"]:
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ── User dashboard ─────────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    db         = get_db()
    pharmacies = db.execute(
        "SELECT * FROM pharmacies WHERE status = 'approved'"
    ).fetchall()
    return render_template("dashboard.html", pharmacies=pharmacies)


# ── Admin dashboard ────────────────────────────────────────────────────────────

@app.route("/admin")
@admin_required
def admin_dashboard():
    db      = get_db()
    pending  = db.execute("SELECT * FROM pharmacies WHERE status = 'pending'").fetchall()
    approved = db.execute("SELECT * FROM pharmacies WHERE status = 'approved'").fetchall()
    rejected = db.execute("SELECT * FROM pharmacies WHERE status = 'rejected'").fetchall()
    users    = db.execute("SELECT id, username, emailaddress, is_admin FROM users").fetchall()
    return render_template(
        "admin_dashboard.html",
        pending=pending,
        approved=approved,
        rejected=rejected,
        users=users
    )


# ── Add pharmacy — any logged-in user can submit (goes to pending) ─────────────

@app.route("/pharmacies/submit", methods=["GET", "POST"])
@login_required
def submit_pharmacy():
    if request.method == "POST":
        name    = request.form.get("pharmacyname", "").strip()
        owner   = request.form.get("ownerdetails", "").strip()
        loc     = request.form.get("location", "").strip()
        contact = request.form.get("contactnumber", "").strip()
        email   = request.form.get("emailaddress", "").strip()
        legal   = request.form.get("legalstatus", "").strip()
        lat     = request.form.get("lat", "").strip()
        lng     = request.form.get("lng", "").strip()

        # Suspended pharmacies must not be submitted
        if legal == "Suspended":
            flash("Suspended pharmacies cannot be submitted.", "danger")
            return render_template("submit_pharmacy.html")

        # Pick the right reference number field based on status
        if legal == "Licensed":
            license_number = request.form.get("license_number", "").strip()
            if not license_number:
                flash("Please provide your license registration number.", "danger")
                return render_template("submit_pharmacy.html")
        elif legal == "Pending":
            license_number = request.form.get("application_number", "").strip()
            if not license_number:
                flash("Please provide your application reference number.", "danger")
                return render_template("submit_pharmacy.html")
        else:
            license_number = None

        if not all([name, owner, loc, contact, email, legal]):
            flash("All fields are required.", "danger")
            return render_template("submit_pharmacy.html")

        try:
            lat = float(lat) if lat else None
            lng = float(lng) if lng else None
        except ValueError:
            lat, lng = None, None

        db = get_db()
        try:
            db.execute(
                """INSERT INTO pharmacies
                   (pharmacyname, ownerdetails, location, contactnumber,
                    emailaddress, legalstatus, license_number, lat, lng, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')""",
                (name, owner, loc, contact, email, legal, license_number, lat, lng)
            )
            db.commit()
            flash("Pharmacy submitted for review. An admin will approve it shortly.", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("A pharmacy with that name already exists.", "danger")

    return render_template("submit_pharmacy.html")


# ── Admin: approve / reject ────────────────────────────────────────────────────

@app.route("/admin/approve/<int:pharmacy_id>", methods=["POST"])
@admin_required
def approve_pharmacy(pharmacy_id):
    db = get_db()
    db.execute(
        "UPDATE pharmacies SET status = 'approved' WHERE id = ?", (pharmacy_id,)
    )
    db.commit()
    flash("Pharmacy approved and is now visible on the map.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/reject/<int:pharmacy_id>", methods=["POST"])
@admin_required
def reject_pharmacy(pharmacy_id):
    db = get_db()
    db.execute(
        "UPDATE pharmacies SET status = 'rejected' WHERE id = ?", (pharmacy_id,)
    )
    db.commit()
    flash("Pharmacy rejected.", "warning")
    return redirect(url_for("admin_dashboard"))


# ── Admin: add pharmacy directly (already approved) ───────────────────────────

@app.route("/admin/add", methods=["POST"])
@admin_required
def add_pharmacy():
    name    = request.form.get("pharmacyname", "").strip()
    owner   = request.form.get("ownerdetails", "").strip()
    loc     = request.form.get("location", "").strip()
    contact = request.form.get("contactnumber", "").strip()
    email   = request.form.get("emailaddress", "").strip()
    legal   = request.form.get("legalstatus", "").strip()
    lat     = request.form.get("lat", "").strip()
    lng     = request.form.get("lng", "").strip()

    if not all([name, owner, loc, contact, email, legal]):
        flash("All fields are required.", "danger")
        return redirect(url_for("admin_dashboard"))

    try:
        lat = float(lat) if lat else None
        lng = float(lng) if lng else None
    except ValueError:
        lat, lng = None, None

    db = get_db()
    try:
        db.execute(
            """INSERT INTO pharmacies
               (pharmacyname, ownerdetails, location, contactnumber,
                emailaddress, legalstatus, lat, lng, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'approved')""",
            (name, owner, loc, contact, email, legal, lat, lng)
        )
        db.commit()
        flash("Pharmacy added and approved.", "success")
    except sqlite3.IntegrityError:
        flash("A pharmacy with that name already exists.", "danger")

    return redirect(url_for("admin_dashboard"))


# ── Admin: delete pharmacy ─────────────────────────────────────────────────────

@app.route("/admin/delete/<int:pharmacy_id>", methods=["POST"])
@admin_required
def delete_pharmacy(pharmacy_id):
    db = get_db()
    db.execute("DELETE FROM pharmacies WHERE id = ?", (pharmacy_id,))
    db.commit()
    flash("Pharmacy deleted.", "info")
    return redirect(url_for("admin_dashboard"))


# ── Admin: promote user to admin ──────────────────────────────────────────────

@app.route("/admin/promote/<int:user_id>", methods=["POST"])
@admin_required
def promote_user(user_id):
    db = get_db()
    db.execute("UPDATE users SET is_admin = 1 WHERE id = ?", (user_id,))
    db.commit()
    flash("User promoted to admin.", "success")
    return redirect(url_for("admin_dashboard"))


# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
