import sqlite3
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "student-portal-secret-key"


def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            full_name TEXT,
            student_id TEXT,
            program TEXT,
            semester TEXT,
            email TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            instructor TEXT,
            status TEXT,
            progress INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS announcements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            date TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            course TEXT,
            deadline TEXT,
            status TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS discussion_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author TEXT,
            message TEXT,
            created_at TEXT
        )
    """)

    # Seed default user
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO users (username, password, full_name, student_id, program, semester, email)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            "admin",
            "admin",
            "Jhansi Bethanapalli",
            "UOW2026IT028",
            "Master of Information Technology",
            "Autumn 2026",
            "jhansi@example.com"
        ))

    # Seed courses
    cur.execute("SELECT COUNT(*) FROM courses")
    if cur.fetchone()[0] == 0:
        sample_courses = [
            ("Data Structures", "Dr. Smith", "In Progress", 78),
            ("Web Development", "Prof. Lee", "Completed", 100),
            ("AI Basics", "Dr. Kumar", "In Progress", 64),
            ("Database Systems", "Dr. Wilson", "Upcoming", 15)
        ]
        cur.executemany("""
            INSERT INTO courses (name, instructor, status, progress)
            VALUES (?, ?, ?, ?)
        """, sample_courses)

    # Seed announcements
    cur.execute("SELECT COUNT(*) FROM announcements")
    if cur.fetchone()[0] == 0:
        sample_announcements = [
            ("Assignment 2 due this Friday", "07 Apr 2026"),
            ("New AI Basics notes uploaded", "06 Apr 2026"),
            ("Web Development quiz scheduled next week", "05 Apr 2026")
        ]
        cur.executemany("""
            INSERT INTO announcements (title, date)
            VALUES (?, ?)
        """, sample_announcements)

    # Seed assignments
    cur.execute("SELECT COUNT(*) FROM assignments")
    if cur.fetchone()[0] == 0:
        sample_assignments = [
            ("Database ER Diagram", "Database Systems", "10 Apr 2026", "Pending"),
            ("AI Reflection Report", "AI Basics", "12 Apr 2026", "In Review"),
            ("Frontend Dashboard UI", "Web Development", "15 Apr 2026", "Submitted")
        ]
        cur.executemany("""
            INSERT INTO assignments (title, course, deadline, status)
            VALUES (?, ?, ?, ?)
        """, sample_assignments)

    conn.commit()
    conn.close()


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


@app.route("/", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        user = conn.execute("""
            SELECT * FROM users WHERE username = ? AND password = ?
        """, (username, password)).fetchone()
        conn.close()

        if user:
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password"

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = get_db_connection()

    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    announcements = conn.execute("SELECT * FROM announcements ORDER BY id DESC LIMIT 3").fetchall()
    assignments = conn.execute("SELECT * FROM assignments ORDER BY id DESC LIMIT 3").fetchall()

    stats = {
        "total_courses": len(courses),
        "overall_progress": int(sum(course["progress"] for course in courses) / len(courses)) if courses else 0,
        "announcements": len(announcements),
        "assignments_due": len([a for a in assignments if a["status"] != "Submitted"])
    }

    conn.close()

    return render_template(
        "dashboard.html",
        active_page="dashboard",
        student=user,
        stats=stats,
        courses=courses,
        announcements=announcements,
        assignments=assignments
    )


@app.route("/courses")
@login_required
def courses():
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()

    return render_template(
        "courses.html",
        active_page="courses",
        student=user,
        courses=courses
    )


@app.route("/assignments", methods=["GET", "POST"])
@login_required
def assignments():
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()

    if request.method == "POST":
        title = request.form["title"]
        course = request.form["course"]
        deadline = request.form["deadline"]
        status = request.form["status"]

        conn.execute("""
            INSERT INTO assignments (title, course, deadline, status)
            VALUES (?, ?, ?, ?)
        """, (title, course, deadline, status))
        conn.commit()

    assignments = conn.execute("SELECT * FROM assignments ORDER BY id DESC").fetchall()
    courses = conn.execute("SELECT * FROM courses").fetchall()
    conn.close()

    return render_template(
        "assignments.html",
        active_page="assignments",
        student=user,
        assignments=assignments,
        courses=courses
    )


@app.route("/announcements")
@login_required
def announcements():
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()
    announcements = conn.execute("SELECT * FROM announcements ORDER BY id DESC").fetchall()
    conn.close()

    return render_template(
        "announcements.html",
        active_page="announcements",
        student=user,
        announcements=announcements
    )


@app.route("/discussion", methods=["GET", "POST"])
@login_required
def discussion():
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()

    if request.method == "POST":
        message = request.form["message"]
        author = user["full_name"]
        created_at = datetime.now().strftime("%d %b %Y %I:%M %p")

        conn.execute("""
            INSERT INTO discussion_posts (author, message, created_at)
            VALUES (?, ?, ?)
        """, (author, message, created_at))
        conn.commit()

    posts = conn.execute("SELECT * FROM discussion_posts ORDER BY id DESC").fetchall()
    conn.close()

    return render_template(
        "discussion.html",
        active_page="discussion",
        student=user,
        posts=posts
    )


@app.route("/profile")
@login_required
def profile():
    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE username = ?", (session["username"],)).fetchone()
    conn.close()

    return render_template(
        "profile.html",
        active_page="profile",
        student=user
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)