from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import joblib

app = Flask(__name__)
app.secret_key = "curiokidz_secret_key_123"

# -----------------------------------------------------
# LOAD AI MODEL + VECTORIZER
# -----------------------------------------------------
vectorizer = joblib.load("nlp/vectorizer.pkl")
classifier = joblib.load("nlp/classifier_model.pkl")

# -----------------------------------------------------
# DB CONNECTION
# -----------------------------------------------------
def get_db_connection():
    conn = sqlite3.connect("database/curiokidz.db")
    conn.row_factory = sqlite3.Row
    return conn

# -----------------------------------------------------
# HOME PAGE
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
            cursor.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                           (username, email, password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            return "❌ Username or Email already exists!"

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

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        else:
            return "❌ Invalid username or password!"

    return render_template("login.html")

# -----------------------------------------------------
# DASHBOARD
# -----------------------------------------------------
@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("dashboard.html", username=session["username"])

# -----------------------------------------------------
# AI ASK PAGE
# -----------------------------------------------------
@app.route("/ask", methods=["GET", "POST"])
def ask():
    if "user_id" not in session:
        return redirect(url_for("login"))

    answer = ""

    if request.method == "POST":
        question = request.form["question"]

        # Convert input to vector for ML model
        q_vec = vectorizer.transform([question])

        # Predict topic
        topic = classifier.predict(q_vec)[0]
        print("PREDICTED TOPIC:", topic)  # Debug log

        # Fetch learning content from SQLite DB
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT explanation, example, videolink FROM content WHERE topic=?", (topic,))
        row = cursor.fetchone()

        if row:
            explanation = row["explanation"]
            example = row["example"]
            video = row["videolink"]

            answer = f"""
                {explanation}<br><br>
                <b>Example:</b> {example}<br><br>
            """

            if video and video != "":
                answer += f"<a href='{video}' target='_blank'>Watch Video</a>"

        else:
            answer = "Sorry, I don't have information about this topic yet."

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
