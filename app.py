from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os
import google.generativeai as genai

app = Flask(__name__)
app.secret_key = "curiokidz_secret_key_123"

# -----------------------------------------------------
# GEMINI 2.5 FLASH CONFIG (v1beta API) — FULLY WORKING
# -----------------------------------------------------
API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not set.")

genai.configure(api_key=API_KEY)

# Your key supports gemini-2.5-flash (v1beta)
gemini_model = genai.GenerativeModel("gemini-2.5-flash")

# -----------------------------------------------------
# DATABASE CONNECTION
# -----------------------------------------------------
def get_db_connection():
    db_path = "C:/Users/om/OneDrive/Desktop/curiokidz/database/curiokidz.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

# -----------------------------------------------------
# HOME
# -----------------------------------------------------
@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("home.html")

# -----------------------------------------------------
# SIGNUP
# -----------------------------------------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, password),
            )
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            conn.close()
            return "❌ Username or email already exists!"

    return render_template("signup.html")

# -----------------------------------------------------
# LOGIN
# -----------------------------------------------------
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

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            return "❌ Invalid username or password!"

    return render_template("login.html")

# -----------------------------------------------------
# DASHBOARD (XP + LEVEL + BADGES)
# -----------------------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT xp, level FROM users WHERE id=?", (session["user_id"],))
    user = cursor.fetchone()

    cursor.execute("SELECT badge_name FROM badges WHERE user_id=?", (session["user_id"],))
    badges = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        username=session["username"],
        xp=user["xp"],
        level=user["level"],
        badges=badges,
    )

# -----------------------------------------------------
# ASK PAGE (GEMINI ANSWER + XP + LEVEL + BADGES)
# -----------------------------------------------------
@app.route("/ask", methods=["GET", "POST"])
def ask():
    if "user_id" not in session:
        return redirect(url_for("login"))

    answer = ""

    if request.method == "POST":
        question = request.form["question"]

        # --------- PROMPT FOR KID-FRIENDLY ANSWERS ----------
        prompt = f"""
You are CurioKidz, a friendly teacher for kids (age 8–14).
Explain the answer in simple English.
Structure:
1. 2–4 line explanation
2. 1 simple example
Keep it friendly.

Question: {question}
"""

        # --------- GEMINI CALL (CORRECT v1beta STRUCTURE) ----------
        try:
            response = gemini_model.generate_content(
                contents=[
                    {
                        "role": "user",
                        "parts": [{"text": prompt}]
                    }
                ]
            )
            raw_answer = response.text.strip()

        except Exception as e:
            raw_answer = f"Sorry, error: {e}"

        answer = raw_answer.replace("\n", "<br>")

        # --------- XP & LEVEL SYSTEM ----------
        conn = get_db_connection()
        cursor = conn.cursor()

        # +10 XP per question
        cursor.execute(
            "UPDATE users SET xp = xp + 10 WHERE id=?",
            (session["user_id"],),
        )
        conn.commit()

        # Fetch updated XP
        cursor.execute(
            "SELECT xp FROM users WHERE id=?",
            (session["user_id"],),
        )
        xp = cursor.fetchone()["xp"]

        # LEVELS
        level = 1
        if xp >= 500: level = 5
        elif xp >= 250: level = 4
        elif xp >= 150: level = 3
        elif xp >= 50: level = 2

        cursor.execute(
            "UPDATE users SET level=? WHERE id=?",
            (level, session["user_id"]),
        )
        conn.commit()

        # --------- BADGES ----------
        def has_badge(name):
            cursor.execute(
                "SELECT COUNT(*) FROM badges WHERE user_id=? AND badge_name=?",
                (session["user_id"], name)
            )
            return cursor.fetchone()[0] > 0

        def give_badge(name):
            if not has_badge(name):
                cursor.execute(
                    "INSERT INTO badges (user_id, badge_name) VALUES (?, ?)",
                    (session["user_id"], name)
                )
                conn.commit()

        # First questions
        if xp <= 30:
            give_badge("Curious Beginner")

        # Level badges
        if level >= 3:
            give_badge("Super Learner")
        if level >= 5:
            give_badge("Brain Master")

        # Keyword badges
        q = question.lower()
        if any(w in q for w in ["plant", "animal", "biology", "photosynthesis"]):
            give_badge("Science Explorer")
        if any(w in q for w in ["add", "sum", "number", "math", "divide"]):
            give_badge("Math Magician")

        conn.close()

    return render_template("ask.html", answer=answer)

# -----------------------------------------------------
# LOGOUT
# -----------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# -----------------------------------------------------
# MAIN
# -----------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)
