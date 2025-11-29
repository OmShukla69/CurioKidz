from flask import Flask, render_template, request, redirect, url_for, session
from flask_bcrypt import Bcrypt
import sqlite3
import os
import datetime

# GOOGLE GENAI SDK
from google.genai import Client
from google.genai.types import Content

app = Flask(__name__)
app.secret_key = "supersecretkey123"
bcrypt = Bcrypt(app)

# ---------------------------
# GOOGLE GEMINI CONFIG
# ---------------------------
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set!")

client = Client(api_key=GEMINI_API_KEY)


# ---------------------------
# DB CONNECTION
# ---------------------------
def get_db_connection():
    conn = sqlite3.connect("database/curiokidz.db")
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------
# SAFE BADGE GIVER
# ---------------------------
def give_badge(user_id, badge_name):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM badges WHERE user_id=? AND badge_name=?", (user_id, badge_name))
    exists = cursor.fetchone()

    if not exists:
        cursor.execute("INSERT INTO badges (user_id, badge_name) VALUES (?, ?)", (user_id, badge_name))
        conn.commit()

    conn.close()


# ---------------------------
# AWARD BADGES (Runs After ask() Commit)
# ---------------------------
def award_badges(uid, xp, level, streak):
    # XP badges
    if xp >= 10: give_badge(uid, "First Question")
    if xp >= 50: give_badge(uid, "Smart Kid")
    if xp >= 100: give_badge(uid, "Genius Kid")

    # Level badges
    if level >= 2: give_badge(uid, "Level 2 Achiever")

    # Streak badges
    if streak >= 3: give_badge(uid, "Streak Starter")
    if streak >= 7: give_badge(uid, "Fire Streak!")
    if streak >= 30: give_badge(uid, "30-Day Legend")

    # Question count badge
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM history WHERE user_id=?", (uid,))
    total = cursor.fetchone()[0]
    conn.close()

    if total >= 10:
        give_badge(uid, "Curious Mind")


# ---------------------------
# ROUTES
# ---------------------------

@app.route("/")
def home():
    return render_template("home.html")


# SIGNUP
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = bcrypt.generate_password_hash(request.form["password"]).decode("utf-8")

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        if cursor.fetchone():
            return "Username already exists!"

        cursor.execute("""
            INSERT INTO users (username, email, password, xp, level, streak_days, last_active)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (username, email, password, 0, 1, 0, None))

        conn.commit()
        conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and bcrypt.check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            return "Incorrect username or password!"

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# DASHBOARD
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT xp, level, streak_days FROM users WHERE id=?", (session["user_id"],))
    user = cursor.fetchone()

    cursor.execute("SELECT badge_name FROM badges WHERE user_id=?", (session["user_id"],))
    badges = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        xp=user["xp"],
        level=user["level"],
        streak=user["streak_days"],
        badges=badges
    )


# ----------------------------------------
# ASK PAGE (AI + XP + LEVEL + STREAK + HISTORY)
# ----------------------------------------
@app.route("/ask", methods=["GET", "POST"])
def ask():
    if "user_id" not in session:
        return redirect(url_for("login"))

    answer = None

    if request.method == "POST":
        question = request.form["question"]

        # AI PROMPT
        prompt = f"""
You are CurioKidz, a friendly AI tutor for kids aged 8–14.
Explain in very simple 3–5 lines.
Add 1 example.
Question: {question}
"""

        # AI RESPONSE
        try:
            response = client.models.generate_content(
                model="models/gemini-2.5-flash",
                contents=[Content(role="user", parts=[{"text": prompt}])]
            )
            raw_answer = response.text.strip()
        except Exception as e:
            raw_answer = f"Error: {e}"

        answer = raw_answer.replace("\n", "<br>")

        # UPDATE USER (XP, LEVEL, STREAK)
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT xp, level, streak_days, last_active FROM users WHERE id=?",
            (session["user_id"],)
        )
        user = cursor.fetchone()

        # XP + LEVEL
        new_xp = user["xp"] + 5
        new_level = (new_xp // 20) + 1

        # STREAK
        today = datetime.date.today()
        streak = user["streak_days"]
        last = user["last_active"]

        if last is None:
            streak = 1
        else:
            diff = (today - datetime.date.fromisoformat(last)).days
            if diff == 1:
                streak += 1
            elif diff > 1:
                streak = 1

        cursor.execute(
            "UPDATE users SET xp=?, level=?, streak_days=?, last_active=? WHERE id=?",
            (new_xp, new_level, streak, today.isoformat(), session["user_id"])
        )

        # HISTORY SAVE
        cursor.execute(
            "INSERT INTO history (user_id, question, answer, asked_at) VALUES (?, ?, ?, ?)",
            (session["user_id"], question, raw_answer, datetime.datetime.now().isoformat())
        )

        conn.commit()
        conn.close()

        # BADGES (AFTER DB CLOSE)
        award_badges(session["user_id"], new_xp, new_level, streak)

    return render_template("ask.html", answer=answer)


# HISTORY PAGE
@app.route("/history")
def history():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT question, answer, asked_at
        FROM history
        WHERE user_id=?
        ORDER BY asked_at DESC
    """, (session["user_id"],))

    rows = cursor.fetchall()
    conn.close()

    return render_template("history.html", history=rows)


# RUN SERVER
if __name__ == "__main__":
    app.run(debug=True)
