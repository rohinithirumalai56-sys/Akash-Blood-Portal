
from flask import Flask, render_template, request, redirect, session, flash
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "akash-local-development-key")

DATABASE = "database.db"


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# CREATE DATABASE TABLES
def create_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS donors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            location TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            blood_group TEXT NOT NULL,
            location TEXT NOT NULL,
            phone TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# DONOR REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        data = request.form

        conn = get_db()

        try:
            conn.execute("""
                INSERT INTO donors
                (name, email, password, blood_group, location, phone)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                data["name"],
                data["email"],
                generate_password_hash(data["password"]),
                data["blood_group"],
                data["location"],
                data["phone"]
            ))

            conn.commit()
            flash("Registration successful! Please login.")
            return redirect("/login")

        except sqlite3.IntegrityError:
            flash("This email is already registered.")

        finally:
            conn.close()

    return render_template("register.html")


# DONOR LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        conn = get_db()

        donor = conn.execute(
            "SELECT * FROM donors WHERE email = ?",
            (request.form["email"],)
        ).fetchone()

        conn.close()

        if donor and check_password_hash(
            donor["password"], request.form["password"]
        ):
            session.clear()
            session["donor_id"] = donor["id"]
            return redirect("/dashboard")

        flash("Invalid email or password.")

    return render_template("login.html")


# DONOR DASHBOARD
@app.route("/dashboard")
def dashboard():

    if "donor_id" not in session:
        return redirect("/login")

    conn = get_db()

    donor = conn.execute(
        "SELECT * FROM donors WHERE id = ?",
        (session["donor_id"],)
    ).fetchone()

    conn.close()

    if donor is None:
        session.clear()
        return redirect("/login")

    return render_template("dashboard.html", donor=donor)


# SEARCH DONORS
@app.route("/search")
def search():

    group = request.args.get("blood_group", "")
    location = request.args.get("location", "")

    conn = get_db()

    donors = conn.execute("""
        SELECT name, blood_group, location
        FROM donors
        WHERE blood_group = ?
        AND location LIKE ?
    """, (group, "%" + location + "%")).fetchall()

    conn.close()

    return render_template("index.html", donors=donors)


# BLOOD REQUEST
@app.route("/request", methods=["GET", "POST"])
def blood_request():

    if request.method == "POST":

        data = request.form

        conn = get_db()

        conn.execute("""
            INSERT INTO requests
            (name, blood_group, location, phone)
            VALUES (?, ?, ?, ?)
        """, (
            data["name"],
            data["blood_group"],
            data["location"],
            data["phone"]
        ))

        conn.commit()
        conn.close()

        flash("Your blood request has been submitted!")
        return redirect("/")

    return render_template("request.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# INITIALIZE DATABASE
create_database()


# RUN WEBSITE
if __name__ == "__main__":
    app.run(debug=True)
