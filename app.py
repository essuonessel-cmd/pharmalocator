from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get("FLASK_SECRET_KEY") or "replace-this-with-a-long-random-secret"

DATABASE = "pharmalocate.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def create_database():
    connection = get_db_connection()

    # Create users table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'owner'
        )
    """)

    # Create pharmacies table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS pharmacies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pharmacy_name TEXT NOT NULL,
            location TEXT NOT NULL,
            address TEXT NOT NULL,
            phone TEXT NOT NULL,
            description TEXT,
            latitude REAL,
            longitude REAL,
            opening_time TEXT,
            closing_time TEXT,
            status TEXT DEFAULT 'Pending Approval',
            owner_id INTEGER REFERENCES users(id)
        )
    """)

    # Create weekly hours table
    connection.execute("""
        CREATE TABLE IF NOT EXISTS weekly_hours (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pharmacy_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            opening_time TEXT,
            closing_time TEXT,
            is_closed INTEGER DEFAULT 0,
            FOREIGN KEY (pharmacy_id) REFERENCES pharmacies(id),
            UNIQUE (pharmacy_id, day)
        )
    """)

    # Add owner_id to existing pharmacies table if missing
    columns = [
        column["name"]
        for column in connection.execute(
            "PRAGMA table_info(pharmacies)"
        ).fetchall()
    ]

    if "owner_id" not in columns:
        connection.execute("""
            ALTER TABLE pharmacies
            ADD COLUMN owner_id INTEGER REFERENCES users(id)
        """)

    connection.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS unique_pharmacy_day
        ON weekly_hours (pharmacy_id, day)
    """)

    connection.commit()
    connection.close()


create_database()


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect(url_for("login"))

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.strip(),)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["user_name"] = user["full_name"]
            session["user_role"] = user["role"]

            flash("Login successful!")

            return redirect(url_for("dashboard"))

        flash("Invalid email or password.")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():

    session.clear()

    flash("You have been logged out successfully.")

    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        full_name = request.form.get("full_name")
        email = request.form.get("email")
        password = request.form.get("password")

        if not full_name or not email or not password:
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        confirm_password = request.form.get("confirm_password")

        if password != confirm_password: 
           flash("Passwords do not match.")
           return redirect(url_for("register"))
        

        connection = get_db_connection()

        existing_user = connection.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        if existing_user:
            connection.close()
            flash("An account with this email already exists.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        connection.execute(
            """
            INSERT INTO users (full_name, email, password, role)
            VALUES (?, ?, ?, ?)
            """,
            (full_name, email, hashed_password, "owner")
        )

        connection.commit()
        connection.close()

        flash("Registration successful! You can now log in.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/pharmacies")
def pharmacies():

    connection = get_db_connection()

    pharmacies = connection.execute(
        "SELECT * FROM pharmacies WHERE status = ? ORDER BY id DESC",
        ("Approved",)
    ).fetchall()

    pharmacy_list = []

    for pharmacy in pharmacies:

        pharmacy_data = dict(pharmacy)

        hours = connection.execute(
            """
            SELECT day, opening_time, closing_time, is_closed
            FROM weekly_hours
            WHERE pharmacy_id = ?
            """,
            (pharmacy["id"],)
        ).fetchall()

        pharmacy_data["weekly_hours"] = [
            dict(hour) for hour in hours
        ]

        pharmacy_list.append(pharmacy_data)

    connection.close()

    return render_template(
        "pharmacies.html",
        pharmacies=pharmacy_list,
        google_maps_api_key=os.environ.get("GOOGLE_MAPS_API_KEY")
    )


@app.route("/dashboard")
def dashboard():

    # Check whether a user is logged in
    if "user_id" not in session:
        flash("Please log in to access your dashboard.")
        return redirect(url_for("login"))

    # Only pharmacy owners can access this dashboard
    if session.get("user_role") != "owner":
        flash("You are not authorized to access this page.")
        return redirect(url_for("login"))

    connection = get_db_connection()

    # Retrieve only this owner's pharmacy
    pharmacy = connection.execute(
        "SELECT * FROM pharmacies WHERE owner_id = ?",
        (session["user_id"],)
    ).fetchone()

    connection.close()

    return render_template(
        "dashboard.html",
        pharmacy=pharmacy
    )



@app.route("/save-pharmacy", methods=["POST"])
def save_pharmacy():

    # Check whether a user is logged in
    if "user_id" not in session:
        flash("Please log in before registering a pharmacy.")
        return redirect(url_for("login"))

    # Get form data
    pharmacy_name = request.form.get("pharmacyName")
    location = request.form.get("location")
    address = request.form.get("address")
    phone = request.form.get("phone")
    description = request.form.get("description")

    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")

    # Validate required fields
    if not all([pharmacy_name, location, address, phone]):
        flash("Please complete all required pharmacy fields.")
        return redirect(url_for("dashboard"))

    # Only pharmacy owners can register pharmacies
    if session.get("user_role") != "owner":
        flash("You are not authorized to register a pharmacy.")
        return redirect(url_for("admin"))

    print("RECEIVED FORM DATA:", request.form)

    connection = get_db_connection()

    connection.execute("""
        INSERT INTO pharmacies (
            pharmacy_name,
            location,
            address,
            phone,
            description,
            latitude,
            longitude,
            owner_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        pharmacy_name,
        location,
        address,
        phone,
        description,
        float(latitude) if latitude else None,
        float(longitude) if longitude else None,
        session["user_id"]
    ))

    connection.commit()
    connection.close()

    flash("Pharmacy registered successfully. Awaiting admin approval.")

    return redirect(url_for("dashboard"))


@app.route("/save-hours", methods=["POST"])
def save_hours():

    pharmacy_id = request.form.get("pharmacy_id")
    opening_time = request.form.get("opening_time")
    closing_time = request.form.get("closing_time")

    if not pharmacy_id or not opening_time or not closing_time:
        return "Please provide all operating hours information.", 400

    connection = get_db_connection()

    connection.execute("""
        UPDATE pharmacies
        SET opening_time = ?, closing_time = ?
        WHERE id = ?
    """, (opening_time, closing_time, pharmacy_id))

    connection.commit()
    connection.close()

    return redirect(url_for("dashboard"))


@app.route("/save-weekly-hours", methods=["POST"])
def save_weekly_hours():

    pharmacy_id = request.form.get("pharmacy_id")

    if not pharmacy_id:
        return "Please save your pharmacy information first.", 400

    connection = get_db_connection()

    days = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    for day in days:

        day_key = day.lower()

        opening_time = request.form.get(f"{day_key}_open")
        closing_time = request.form.get(f"{day_key}_close")

        is_closed = 1 if request.form.get(f"{day_key}_closed") else 0

        if not is_closed and (not opening_time or not closing_time):
            connection.close()
            return f"Please provide opening and closing times for {day}, or mark it as closed.", 400

        connection.execute("""
            INSERT INTO weekly_hours
            (pharmacy_id, day, opening_time, closing_time, is_closed)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(pharmacy_id, day) DO UPDATE SET
                opening_time = excluded.opening_time,
                closing_time = excluded.closing_time,
                is_closed = excluded.is_closed
        """, (pharmacy_id, day, opening_time, closing_time, is_closed))

    connection.commit()
    connection.close()

    return redirect(url_for("dashboard"))

@app.route("/admin")
def admin():

    # Check whether a user is logged in
    if "user_id" not in session:
        flash("Please log in to access the admin dashboard.")
        return redirect(url_for("login"))

    # Only administrators can access this page
    if session.get("user_role") != "admin":
        flash("Access denied. Administrator privileges required.")
        return redirect(url_for("dashboard"))

    connection = get_db_connection()

    pharmacies = connection.execute(
        "SELECT * FROM pharmacies ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return render_template(
        "admin_dashboard.html",
        pharmacies=pharmacies
    )
@app.route("/pharmacy-details")
def pharmacy_details():

    pharmacy_id = request.args.get("id")

    connection = get_db_connection()

    pharmacy = connection.execute(
        "SELECT * FROM pharmacies WHERE id = ? AND status = ?",
        (pharmacy_id, "Approved")
    ).fetchone()

    if pharmacy is None:
        connection.close()
        return "Pharmacy not found.", 404

    # Retrieve weekly operating hours
    hours = connection.execute(
        """
       SELECT day, opening_time, closing_time, is_closed
       FROM weekly_hours
       WHERE pharmacy_id = ?
       ORDER BY CASE day
          WHEN 'Monday' THEN 1
          WHEN 'Tuesday' THEN 2
          WHEN 'Wednesday' THEN 3
          WHEN 'Thursday' THEN 4
          WHEN 'Friday' THEN 5
          WHEN 'Saturday' THEN 6
          WHEN 'Sunday' THEN 7
       END
        """,
        (pharmacy_id,)
    ).fetchall()

    connection.close()

    return render_template(
        "pharmacy_details.html",
        pharmacy=dict(pharmacy),
        weekly_hours=[dict(row) for row in hours]
    )

@app.route("/approve-pharmacy/<int:pharmacy_id>", methods=["POST"])
def approve_pharmacy(pharmacy_id):

    connection = get_db_connection()

    connection.execute(
        "UPDATE pharmacies SET status = ? WHERE id = ?",
        ("Approved", pharmacy_id)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("admin"))

@app.route("/reject-pharmacy/<int:pharmacy_id>", methods=["POST"])
def reject_pharmacy(pharmacy_id):

    connection = get_db_connection()

    connection.execute(
        "UPDATE pharmacies SET status = ? WHERE id = ?",
        ("Rejected", pharmacy_id)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)